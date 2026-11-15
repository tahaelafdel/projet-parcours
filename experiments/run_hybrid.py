"""Exécute un run hybride synchrone M12 ou sa qualification de 24 heures."""

import argparse
import asyncio
import json
from collections import Counter
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from backend.agents.openjev_adapter import OpenJEV
from backend.agents.scheduler import Scheduler
from backend.api.app import MAP_CONFIG, MODEL_CONFIG, replay_metadata
from backend.api.session import Live, Replay
from backend.config import load_run, mapping
from backend.replay import Journal, digest
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario
from experiments.analyze import MATRIX
from experiments.hybrid import allocate, wave


async def run_hybrid(
    folder, seed, pilot, retrieval=True, all_large=False, openjev=None
):
    config = Path("configs/runs/baseline.yaml")
    run = replace(
        load_run(config),
        seed=seed,
        roles={"rule": 0, "small": 0, "large": 60}
        if all_large
        else {"rule": 42, "small": 12, "large": 6},
    )
    if pilot:
        run = replace(
            run, scenario=run.scenario | {"clock": run.scenario["clock"] | {"days": 1}}
        )
    sim = Baseline(Scenario(run, MAP_CONFIG))
    allocation = (
        dict.fromkeys(sim.world.residents, "large")
        if all_large
        else allocate(sim.world.residents, run.scenario["profiles"])
    )
    metadata = replay_metadata(config, run, True)
    metadata["configuration"].update(seed=seed, roles=run.roles)
    metadata.update(
        profiles=allocation,
        policy="hybrid_sync_all_large"
        if all_large
        else "hybrid_sync_openjev"
        if openjev
        else "hybrid_sync",
        pilot=pilot,
        retrieval=retrieval,
    )
    metadata["experiment_sha256"] = {
        path.as_posix(): sha256(path.read_bytes()).hexdigest()
        for path in (
            Path("experiments/run_hybrid.py"),
            Path("experiments/hybrid.py"),
            MATRIX,
        )
    }
    models = mapping(MODEL_CONFIG)
    wall_clock_cap = mapping(MATRIX)["wall_clock_cap_seconds"]
    schedulers = {size: Scheduler("sync") for size in ("small", "large")}
    folder.mkdir(parents=True)
    path = folder / "replay.jsonl"
    if openjev:
        # Appel de chauffe hors journal : le premier appel charge les noyaux GPU.
        from backend.agents.decisions import Action, Context

        await OpenJEV(openjev).decide(
            Context(
                "chauffe", 0, 0, 0, "parent", "domicile", False, False, "maintenir"
            ),
            (Action.FOLLOW_ROUTINE, Action.STAY_HOME),
        )
    started = perf_counter()
    applied = Counter()
    with path.open("x", encoding="utf-8") as stream:
        live = Live(sim, None, folder / "audit.sqlite3", Journal(stream, metadata))
        hashes = [digest(live.frame)]
        try:
            for tick in range(live.end):
                if perf_counter() - started > wall_clock_cap:
                    raise TimeoutError("Plafond de durée dépassé")
                proposals, inference = {}, []
                if tick % 24 in sim.data["clock"]["decision_hours"]:
                    proposals = await wave(
                        live,
                        schedulers,
                        models,
                        allocation,
                        retrieval=retrieval,
                        openjev=OpenJEV(openjev) if openjev else None,
                    )
                    for scheduler in schedulers.values():
                        inference.extend(scheduler.journal)
                        scheduler.journal.clear()
                    print(f"Pas {tick}: {len(inference)} appels", flush=True)
                live.update(advance=True, overrides=proposals, inference=inference)
                for agent in proposals:
                    if live.decisions.get(agent, {}).get("reason") in (
                        "Choix structuré",
                        "Maximum du score OpenJEV",
                    ):
                        applied[allocation[agent]] += 1
                hashes.append(digest(live.frame))
        finally:
            live.repo.close()
            for scheduler in schedulers.values():
                await scheduler.close()
    elapsed = perf_counter() - started
    if hashes != [digest(frame) for frame in Replay(path).frames]:
        raise RuntimeError("Divergence au rejeu")
    opportunities = {size: run.roles[size] * live.end // 12 for size in schedulers}
    counts = {size: dict(scheduler.counters) for size, scheduler in schedulers.items()}
    result = {
        "seed": seed,
        "pilot": pilot,
        "retrieval": retrieval,
        "all_large": all_large,
        "openjev": openjev,
        "duration_s": elapsed,
        "frames": len(hashes),
        "opportunities": opportunities,
        "scheduler": counts,
        "applied": dict(applied),
        "eligible": not pilot
        and all(applied[size] >= 0.8 * opportunities[size] for size in schedulers),
    }
    (folder / "run.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--seed", type=int, choices=mapping(MATRIX)["seeds"], default=4207
    )
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--without-retrieval", action="store_true")
    parser.add_argument("--all-large", action="store_true")
    parser.add_argument(
        "--openjev", help="Identifiant du service OpenJEV local (port 8791)"
    )
    args = parser.parse_args()
    asyncio.run(
        run_hybrid(
            args.folder,
            args.seed,
            args.pilot,
            not args.without_retrieval,
            args.all_large,
            args.openjev,
        )
    )
