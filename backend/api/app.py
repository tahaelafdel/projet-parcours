import asyncio
import hashlib
import json
import sqlite3
import subprocess
from contextlib import AsyncExitStack, asynccontextmanager, closing, suppress
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, ConfigDict

from ..config import load_run, mapping
from ..agents.benchmark_m07 import StructuredBenchmark
from ..agents.decisions import ROUTINE, current_actions, world_context
from ..agents.chat_model import ChatDecision
from ..agents.combined import CombinedDecision
from ..agents.openjev_adapter import OpenJEV
from ..agents.scheduler import Request, Scheduler
from ..simulation.baseline import Baseline
from ..simulation.world import Scenario
from ..replay import Journal
from ..memory.repository import CORPUS, NeuralEmbedder, configure_embeddings
from .session import Live, Replay, packet

MAP_CONFIG = Path("configs/scenarios/corvale_map.yaml")
MODEL_CONFIG = Path("configs/models/llamacpp_m06.yaml")
GPU_CONFIG = Path("configs/models/gpu.yaml")
PROFILE_CONFIG = Path("configs/scenarios/profils_m06.yaml")


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: str
    value: int | None = None


def openjev_agents(residents, count):
    """Choisit les habitants décidés par OpenJEV, répartis entre les profils."""
    ordered = sorted(residents, key=lambda key: (residents[key].profile, key))
    if not count or count >= len(ordered):
        return ordered
    step = len(ordered) / count
    return sorted(ordered[int(i * step)] for i in range(count))


def panel_groups(residents, panel):
    """Répartit les habitants entre les modèles du panel : groupes disjoints,
    proportionnels aux parts, chacun réparti entre les profils."""
    total = len(residents)
    raw = [(name, share * total / 100) for name, share in panel]
    counts = {name: int(value) for name, value in raw}
    left = min(total, round(sum(value for _, value in raw))) - sum(counts.values())
    for name, value in sorted(raw, key=lambda item: (-(item[1] % 1), item[0]))[:left]:
        counts[name] += 1
    chosen = openjev_agents(residents, sum(counts.values()))
    # Distribution pondérée régulière : chaque modèle reçoit des habitants de
    # tous les profils plutôt qu'un bloc contigu.
    groups = {name: [] for name, _ in panel}
    credit = dict.fromkeys(groups, 0.0)
    for agent in chosen:
        for name in groups:
            credit[name] += counts[name]
        name = max(
            (n for n in groups if len(groups[n]) < counts[n]),
            key=lambda n: (credit[n], -list(groups).index(n)),
        )
        credit[name] -= len(chosen)
        groups[name].append(agent)
    return {name: sorted(agents) for name, agents in groups.items() if agents}


def decider(spec):
    """OpenJEV, un modèle génératif de configs/models/gpu.yaml, ou les deux :
    OpenJEV choisit l'action et le modèle local rédige le reste."""
    models = mapping(GPU_CONFIG)["models"]

    def writer(name):
        return ChatDecision(
            name, spec.get("port") or models[name]["port"], models[name]["sha256"]
        )

    if spec.get("llm") and spec.get("model"):
        openjev = OpenJEV(spec["model"], spec.get("openjev_port", 8791))
        return CombinedDecision(openjev, writer(spec["llm"])), f"openjev+{spec['llm']}"
    if spec.get("llm"):
        return writer(spec["llm"]), spec["llm"]
    return OpenJEV(spec.get("model", "open-jev"), spec.get("port", 8791)), "openjev"


async def openjev_step(
    session, scheduler, provider, agents, autonomy=None, progress=None
):
    """Une vague de décisions d'un modèle.

    Synchrone : un habitant après l'autre, le monde attend. Asynchrone : les
    demandes partent à l'heure de décision, le monde continue, et chaque appel
    rend ici les réponses arrivées depuis le pas précédent.

    progress (synchrone, facultatif) : dictionnaire tenu par l'appelant qui garde
    les décisions déjà rendues pour le pas en cours. Après une pause, la vague
    reprend au premier habitant sans réponse au lieu de tout recommencer."""
    sim = session.sim
    deciding = sim.clock.tick % 24 in sim.data["clock"]["decision_hours"]
    free = (
        isinstance(provider, (ChatDecision, CombinedDecision))
        if autonomy is None
        else autonomy
    )

    def request_for(agent):
        if free:
            sim.autonomous.add(agent)
        context = decision_context(session, agent, autonomy=free)
        # Seules les actions réalisables à cet instant sont proposées au modèle.
        allowed = tuple(a for a in ROUTINE.values() if a in current_actions(context))
        # Raison, croyance, message et lieu : modèles génératifs seulement.
        # OpenJEV note chaque option séparément (environ 9 s pour quatre questions).
        timeout = 40 if isinstance(provider, CombinedDecision) else 20 if free else 8
        return Request(context, provider, allowed, timeout)

    def current(key):
        return decision_context(session, key)

    if scheduler.mode == "async":
        requests = (
            [request_for(a) for a in agents if a not in scheduler.pending]
            if deciding
            else []
        )
        return await scheduler.collect(requests, current)
    if not deciding:
        return {}
    if progress is None:
        progress = {}
    if progress.get("tick") != sim.clock.tick:
        progress.clear()
        progress.update(tick=sim.clock.tick, done=set(), accepted={})
    for agent in agents:
        if session.paused:
            break
        if agent in progress["done"]:
            continue
        progress["accepted"].update(
            await scheduler.collect([request_for(agent)], current)
        )
        progress["done"].add(agent)
    return dict(progress["accepted"])


def panel_providers(spec, residents):
    """Un décideur par modèle du panel ; OpenJEV, s'il est demandé, est partagé
    et décide l'action de tous les habitants confiés à un modèle."""
    models = mapping(GPU_CONFIG)["models"]
    scorer = (
        OpenJEV(spec["model"], spec.get("openjev_port", 8791))
        if spec.get("model")
        else None
    )
    groups = {}
    for name, agents in panel_groups(residents, spec["panel"]).items():
        writer = ChatDecision(name, models[name]["port"], models[name]["sha256"])
        if scorer:
            groups[f"openjev+{name}"] = (CombinedDecision(scorer, writer), agents)
        else:
            groups[name] = (writer, agents)
    return groups


async def clock(session, scheduler=None, openjev=None):
    if openjev and openjev.get("panel"):
        await panel_clock(session, scheduler.mode, openjev)
        return
    if openjev:
        provider, label = decider(openjev)
        agents = openjev_agents(session.sim.world.residents, openjev.get("agents", 0))
        session.assigned = dict.fromkeys(agents, label)
        session.evidence_path = (
            Path("results/parties") / f"preuves-{session.id[:8]}.jsonl"
        )
    if scheduler and not openjev:
        models = mapping(MODEL_CONFIG)
        profiles = mapping(PROFILE_CONFIG)
    last_request = {}
    submitted = 0
    archived = 0
    progress = {}
    while True:
        await asyncio.sleep(0.6 / session.speed)
        if not session.paused and not session.frame["finished"]:
            if not scheduler:
                session.update(advance=True)
                continue
            if openjev:
                proposals = await openjev_step(
                    session, scheduler, provider, agents, progress=progress
                )
            else:
                proposals, submitted = await scheduled_step(
                    session, scheduler, models, profiles, last_request, submitted
                )
            if not session.paused:
                session.update(
                    advance=True,
                    overrides=proposals,
                    inference=scheduler.journal[archived:],
                )
                archived = len(scheduler.journal)


async def panel_clock(session, mode, spec):
    """Boucle d'horloge avec plusieurs modèles à la fois (un ordonnanceur par modèle)."""
    groups = panel_providers(spec, session.sim.world.residents)
    session.assigned = {
        agent: label for label, (_, agents) in groups.items() for agent in agents
    }
    session.evidence_path = Path("results/parties") / f"preuves-{session.id[:8]}.jsonl"
    session.frame = session.capture([])
    schedulers = {label: Scheduler(mode, late="apply", serial=True) for label in groups}
    archived = dict.fromkeys(groups, 0)
    progress = {label: {} for label in groups}
    try:
        while True:
            await asyncio.sleep(0.6 / session.speed)
            if session.paused or session.frame["finished"]:
                continue
            proposals = {}
            for label, (provider, agents) in groups.items():
                proposals.update(
                    await openjev_step(
                        session,
                        schedulers[label],
                        provider,
                        agents,
                        progress=progress[label],
                    )
                )
                if session.paused:
                    break
            if session.paused:
                continue
            inference = []
            for label, scheduler in schedulers.items():
                inference.extend(scheduler.journal[archived[label] :])
                archived[label] = len(scheduler.journal)
            session.update(advance=True, overrides=proposals, inference=inference)
    finally:
        for scheduler in schedulers.values():
            await scheduler.close()


def decision_context(session, agent, autonomy=False):
    sim = session.sim
    resident = sim.world.residents[agent]
    tick = sim.clock.tick
    query = "bulletin rumeur contacts boutique"
    if sim.extended:
        query += " test masque voisin"
    hits = session.repo.search(agent, query, through_tick=tick, limit=3)
    context = world_context(
        sim,
        resident,
        sim.rule(resident)[0],
        facts=(
            (
                *session.last_decision(agent),
                *session.extended_facts(agent),
                *session.received_messages(agent, tick),
            )
            if autonomy
            else ()
        ),
        memories=[r["text"] for r in hits],
    )
    if autonomy:
        context = replace(context, choices=session.choices_for(agent, tick))
    return context


async def scheduled_step(
    session,
    scheduler,
    models,
    profiles,
    last_request,
    submitted,
    *,
    require_episode=True,
):
    sim = session.sim
    tick = sim.clock.tick
    requests = []
    if tick % 24 in sim.data["clock"]["decision_hours"]:
        for agent, profile in sorted(profiles.items()):
            if (
                submitted >= 3
                or agent not in sim.world.residents
                or agent in scheduler.pending
                or sum(row["agent"] == agent for row in scheduler.journal) >= 2
            ):
                continue
            if require_episode:
                episodes = session.repo.visible(agent, tick, ("episode",))
                if not episodes or episodes[0]["id"] == last_request.get(agent):
                    continue
                last_request[agent] = episodes[0]["id"]
            model = models[profile["size"]]
            requests.append(
                Request(
                    decision_context(session, agent),
                    StructuredBenchmark(
                        model["model"], model["port"], model.get("sha256")
                    ),
                    tuple(ROUTINE[a] for a in profile["allowed"]),
                    8,
                )
            )
            submitted += 1
    proposals = await scheduler.collect(
        requests, lambda agent: decision_context(session, agent)
    )
    return proposals, submitted


def apply_overrides(run, overrides):
    """Remplace population, graine ou mode sans modifier le fichier de run."""
    changes = {}
    if overrides.get("population") is not None:
        population = int(overrides["population"])
        if not 2 <= population <= 200:
            raise ValueError("population: entre 2 et 200 habitants attendus")
        changes.update(
            population=population, roles={"rule": population, "small": 0, "large": 0}
        )
    if overrides.get("seed") is not None:
        changes["seed"] = int(overrides["seed"])
    if overrides.get("mode") is not None:
        if overrides["mode"] not in ("sync", "async"):
            raise ValueError("mode: sync ou async attendu")
        changes["mode"] = overrides["mode"]
    return replace(run, **changes) if changes else run


def make_app(
    config: Path,
    record: Path | None = None,
    replay: Path | None = None,
    memory_db: Path | None = None,
    local_models: bool = False,
    projection: Path | None = None,
    journal_path: Path | None = None,
    overrides: dict | None = None,
    openjev: dict | None = None,
    embeddings: str | None = None,
    kafka: str | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app):
        async with AsyncExitStack() as stack:
            if embeddings:
                configure_embeddings(NeuralEmbedder(embeddings))
                stack.callback(configure_embeddings, None)
            if replay is None:
                run = apply_overrides(load_run(config), overrides or {})
                if run.roles["small"] or run.roles["large"]:
                    raise ValueError(
                        "La passerelle attend la configuration de base à règles"
                    )
                sim = Baseline(Scenario(run, MAP_CONFIG))
                if record:
                    record.parent.mkdir(parents=True, exist_ok=True)
                stream = (
                    stack.enter_context(record.open("x", encoding="utf-8"))
                    if record
                    else None
                )
                database = memory_db
                if database is None:
                    temp = stack.enter_context(TemporaryDirectory(dir=Path.cwd()))
                    database = Path(temp) / "memory.sqlite3"
                journal = None
                if journal_path:
                    journal_path.parent.mkdir(parents=True, exist_ok=True)
                    journal = Journal(
                        stack.enter_context(journal_path.open("x", encoding="utf-8")),
                        replay_metadata(config, run, local_models),
                    )
                bridge = None
                if kafka:
                    from .kafka_bridge import KafkaBridge

                    folder = stack.enter_context(TemporaryDirectory(dir=Path.cwd()))
                    bridge = KafkaBridge(
                        kafka, Path(folder), schema_version=3 if sim.extended else 2
                    )
                    stack.callback(bridge.close)
                    app.state.projection = bridge.projection
                live = Live(sim, stream, database, journal)
                if bridge:
                    live.bridge = bridge
                    live.frame = live.capture([])
                app.state.session = live
                stack.callback(app.state.session.repo.close)
            else:
                app.state.session = Replay(replay)
            if local_models and openjev:
                raise ValueError("Choisir Gemma ou OpenJEV, pas les deux")
            use_models = (local_models or openjev) and replay is None
            scheduler = (
                Scheduler(
                    run.mode,
                    late="apply" if openjev else "discard",
                    serial=bool(openjev),
                )
                if use_models
                else None
            )
            app.state.scheduler = scheduler
            task = asyncio.create_task(
                clock(
                    app.state.session,
                    scheduler,
                    openjev if replay is None else None,
                )
            )
            try:
                yield
            finally:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task
                if scheduler:
                    await scheduler.close()

    app = FastAPI(title="FIÈVRE GRISE · Corvale", lifespan=lifespan)
    app.state.projection = projection

    @app.get("/kafka")
    def kafka_state():
        """État courant du pont Kafka : file, publication, projection, coupures."""
        bridge = getattr(app.state.session, "bridge", None)
        return bridge.snapshot() if bridge else {"active": False}

    @app.websocket("/kpi/{run_id}")
    async def kpi(websocket: WebSocket, run_id: str):
        projection = app.state.projection
        if projection is None:
            await websocket.close(code=1008)
            return
        await websocket.accept()
        last = 0
        try:
            while True:
                with closing(
                    sqlite3.connect(
                        projection.absolute().as_uri() + "?mode=ro", uri=True
                    )
                ) as db:
                    rows = db.execute(
                        """SELECT i.seq,i.body,t.kafka_received_at,t.projected_at
                        FROM inbox i JOIN metric_timings t USING(event_id)
                        WHERE i.run_id=? AND i.seq>? ORDER BY i.seq LIMIT 400""",
                        (run_id, last),
                    ).fetchall()
                for last, body, received, projected in rows:
                    await websocket.send_json(
                        json.loads(body)
                        | {"kafka_received_at": received, "projected_at": projected}
                    )
                try:
                    message = await asyncio.wait_for(websocket.receive(), timeout=0.05)
                except TimeoutError:
                    continue
                if message["type"] == "websocket.disconnect":
                    return
        except WebSocketDisconnect:
            pass

    @app.get("/causality")
    async def causality():
        scheduler = app.state.scheduler
        return (
            {
                "mode": scheduler.mode,
                "counters": scheduler.counters,
                "journal": scheduler.journal,
            }
            if scheduler
            else None
        )

    @app.get("/health")
    async def health():
        state = app.state.session.frame
        return {
            key: state[key] for key in ("session", "mode", "revision", "tick", "paused")
        }

    @app.post("/commands")
    async def command(request: Command):
        try:
            app.state.session.command(request.action, request.value)
        except ValueError as error:
            raise HTTPException(409, str(error)) from error
        return {"accepted": request.action}

    @app.websocket("/stream")
    async def stream(websocket: WebSocket):
        await websocket.accept()
        previous = None
        try:
            while True:
                current = app.state.session.frame
                if previous is None or current["revision"] != previous["revision"]:
                    await websocket.send_json(packet(current, previous))
                    previous = current
                try:
                    message = await asyncio.wait_for(websocket.receive(), timeout=0.05)
                except TimeoutError:
                    continue
                if message["type"] == "websocket.disconnect":
                    break
                await websocket.close(code=1008)
                break
        except WebSocketDisconnect:
            pass

    return app


def replay_metadata(config, run, local_models):
    root = Path(__file__).resolve().parents[1]
    commit = None
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "--verify", "HEAD"],
            cwd=root.parent,
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        pass
    configuration = mapping(config)
    return {
        "commit": commit,
        "seed": run.seed,
        "scenario": run.scenario,
        "configuration": configuration,
        "map_configuration": mapping(MAP_CONFIG),
        "ollama_configuration": mapping(config.parent / configuration["models"]),
        "models": mapping(MODEL_CONFIG) if local_models else {},
        "profiles": mapping(PROFILE_CONFIG) if local_models else {},
        "corpus": json.loads(CORPUS.read_bytes()),
        "code_sha256": {
            str(p.relative_to(root)).replace("\\", "/"): hashlib.sha256(
                p.read_bytes()
            ).hexdigest()
            for p in sorted(root.rglob("*.py"))
        },
    }
