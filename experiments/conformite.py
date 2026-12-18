"""Campagnes de mise en conformité (plan : docs/historique/plan_conformite.md).

Bras : A règles ; P Phi-4 mini action seule ; L Phi-4 mini autonome avec
messages rédigés ; Pa comme P en asynchrone ; H hybride Gemma 4B/1B/règles ;
G Gemma 4B pour tous. Les serveurs llama.cpp CUDA des modèles utilisés doivent
écouter sur les ports de configs/models/gpu.yaml.
"""

import argparse
import asyncio
import json
import subprocess
import tempfile
import threading
import time
from collections import Counter
from dataclasses import replace
from pathlib import Path
from statistics import mean, median
from time import perf_counter

from backend.agents.chat_model import ChatDecision
from backend.agents.combined import CombinedDecision
from backend.agents.openjev_adapter import OpenJEV
from backend.agents.scheduler import Scheduler
from backend.api.app import GPU_CONFIG, openjev_agents, openjev_step
from backend.api.session import Live
from backend.config import load_run, mapping
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario
from experiments.analyze import MATRIX, write_csv
from experiments.hybrid import allocate

ARMS = {
    "A": {},
    "P": {"model": "phi4-mini", "share": 18},
    "L": {"model": "phi4-mini", "share": 18, "autonomy": True},
    "Pa": {"model": "phi4-mini", "share": 18, "mode": "async"},
    "H": {"hybrid": {"large": "gemma3-4b", "small": "gemma3-1b"}},
    "G": {"model": "gemma3-4b", "share": 0},
    # OpenJEV choisit l'action ; avec "writer", un modèle local rédige le reste.
    "O": {"openjev": True, "share": 18},
    "J": {"openjev": True, "writer": "gemma3-1b", "share": 18, "autonomy": True},
    # Avenant du 21 novembre : mêmes 18 habitants, tous Gemma 4B ; monde deux
    # fois plus lent en asynchrone ; rédacteur Gemma 4B.
    "H2": {"hybrid": {"large": "gemma3-4b", "small": "gemma3-4b"}},
    "Pb": {"model": "phi4-mini", "share": 18, "mode": "async", "tick": 0.5},
    "J4": {"openjev": True, "writer": "gemma3-4b", "share": 18, "autonomy": True},
}
TICK_SECONDS = 0.25


def groups_for(arm, sim):
    """Répartition des habitants entre les modèles du bras."""
    spec = ARMS[arm]
    models = mapping(GPU_CONFIG)["models"]

    def provider(name):
        return ChatDecision(name, models[name]["port"], models[name]["sha256"])

    if "hybrid" in spec:
        allocation = allocate(sim.world.residents, sim.data["profiles"])
        groups = {}
        for size, name in spec["hybrid"].items():
            members = [a for a, s in allocation.items() if s == size]
            known = groups[name][1] if name in groups else []
            groups[name] = (provider(name), sorted([*known, *members]))
        return groups
    if spec.get("openjev"):
        agents = openjev_agents(sim.world.residents, spec["share"])
        scorer = OpenJEV("open-jev", 8791)
        if spec.get("writer"):
            label = "openjev+" + spec["writer"]
            return {label: (CombinedDecision(scorer, provider(spec["writer"])), agents)}
        return {"openjev": (scorer, agents)}
    if "model" in spec:
        agents = openjev_agents(sim.world.residents, spec["share"])
        return {spec["model"]: (provider(spec["model"]), agents)}
    return {}


async def play(live, groups, mode, autonomy, tick=TICK_SECONDS):
    schedulers = {name: Scheduler(mode, late="apply", serial=True) for name in groups}
    choices = Counter()
    try:
        for _ in range(live.end):
            overrides = {}
            for name, (provider, agents) in groups.items():
                overrides.update(
                    await openjev_step(
                        live, schedulers[name], provider, agents, autonomy=autonomy
                    )
                )
            live.update(advance=True, overrides=overrides)
            for agent in overrides:
                choix = live.decisions.get(agent, {}).get("choix", {})
                choices.update(f"choix_{key}" for key in choix)
            if mode == "async":
                await asyncio.sleep(tick)
    finally:
        for scheduler in schedulers.values():
            await scheduler.close()
    return schedulers, choices


class Power:
    """Puissance du GPU échantillonnée chaque seconde pendant un run."""

    def __init__(self):
        self.samples = []
        self.idle = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)

    @staticmethod
    def read():
        try:
            out = subprocess.run(
                ["nvidia-smi", "--query-gpu=power.draw", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True,
                timeout=5,
            ).stdout
            return float(out.splitlines()[0])
        except (OSError, ValueError, IndexError, subprocess.SubprocessError):
            return None

    def _loop(self):
        while not self._stop.wait(1.0):
            value = self.read()
            if value is not None:
                self.samples.append(value)

    def start(self):
        # Puissance de repos : moyenne de cinq mesures avant le run, modèles chargés.
        rest = []
        for _ in range(5):
            value = self.read()
            if value is not None:
                rest.append(value)
            time.sleep(1.0)
        self.idle = mean(rest) if rest else None
        self._thread.start()

    def stop(self, seconds):
        self._stop.set()
        self._thread.join()
        if not self.samples or self.idle is None:
            return {"gpu_idle_w": None, "gpu_gross_wh": None, "gpu_net_wh": None}
        gross = mean(self.samples) * seconds
        return {
            "gpu_idle_w": round(self.idle, 1),
            "gpu_gross_wh": round(gross / 3600, 3),
            "gpu_net_wh": round((gross - self.idle * seconds) / 3600, 3),
        }


def run(seed, arm, scenario, days=0):
    spec = ARMS[arm]
    config = replace(load_run(Path(f"configs/runs/{scenario}.yaml")), seed=seed)
    if days:
        config = replace(
            config,
            scenario=config.scenario
            | {"clock": config.scenario["clock"] | {"days": days}},
        )
    sim = Baseline(Scenario(config, Path("configs/scenarios/corvale_map.yaml")))
    power = Power()
    power.start()
    started = perf_counter()
    with tempfile.TemporaryDirectory() as folder:
        live = Live(sim, None, Path(folder) / "memoire.sqlite3")
        live.paused = False
        groups = groups_for(arm, sim)
        for name, (_, agents) in groups.items():
            live.assigned.update(dict.fromkeys(agents, name))
        try:
            schedulers, choices = asyncio.run(
                play(
                    live,
                    groups,
                    spec.get("mode", "sync"),
                    spec.get("autonomy", False),
                    spec.get("tick", TICK_SECONDS),
                )
            )
            frame = live.frame
            language = dict(live.language)
            examples = [
                {
                    "alerte": key,
                    "croyance_auteur": belief,
                    "cause_lue": carried,
                    "destinataire": target,
                    "texte": text,
                }
                for key, (carried, belief, text, target) in list(live.written.items())
            ]
        finally:
            live.repo.close()
    curve = {point["tick"]: point for point in frame["curve"]}
    end = curve[max(curve)]
    if max(curve) != live.end:
        raise RuntimeError(f"Run incomplet : {max(curve)} pas")
    journal = [row for s in schedulers.values() for row in s.journal]
    status = Counter(row["status"] for row in journal)
    delays = [d for s in schedulers.values() for d in s.delays]
    tokens = sum(
        row.get("evidence", {}).get("input_tokens", 0)
        + row.get("evidence", {}).get("output_tokens", 0)
        for row in journal
    )
    proposed = [
        (
            str(row.get("action")),
            row.get("evidence", {}).get("action_proposee_par_le_redacteur"),
        )
        for row in journal
        if row.get("evidence", {}).get("action_proposee_par_le_redacteur")
    ]
    window = [t for t in range(24, min(169, live.end + 1), 24) if t in curve]
    population = len(frame["agents"])
    written = language.get("messages_written", 0)
    checked = language.get("role_checked", 0)
    return {
        "scenario": scenario,
        "seed": seed,
        "arm": arm,
        "ticks": max(curve),
        "consensus_j1_j7": mean(curve[t]["consensus"] for t in window),
        "consensus_final": end["consensus"],
        "accuracy_final": end["accuracy"],
        "infections": population - end["S"],
        "contacts_per_day": end["contacts_per_day"],
        "precautions_final": end["precautions"],
        "emergence": end["emergence"],
        "emergence_day": end["emergence_day"],
        "model_agents": sum(len(agents) for _, agents in groups.values()),
        "model_calls": len(journal),
        "model_applied": status["accepted"] + status["accepted_late"],
        "late_applied": status["accepted_late"],
        "refused": len(journal) - status["accepted"] - status["accepted_late"],
        "delay_mean_ticks": round(mean(delays), 2) if delays else 0,
        "delay_max_ticks": max(delays) if delays else 0,
        "tokens": tokens,
        "messages_written": written,
        "messages_faithful": language.get("messages_faithful", 0),
        "messages_distorted": language.get("messages_distorted", 0),
        "messages_vague": language.get("messages_vague", 0),
        "beliefs_after_written": language.get("beliefs_after_written", 0),
        "beliefs_changed_by_model": choices["choix_croyance"],
        "role_checked": checked,
        "role_exits": language.get("role_exits", 0),
        "writer_proposals": len(proposed),
        "openjev_overrides_writer": sum(a != b for a, b in proposed),
        "duration_s": round(perf_counter() - started, 1),
        **power.stop(perf_counter() - started),
        "_messages": examples,
    }


def collect(output, plan, seeds, days):
    rows = []
    for index, seed in enumerate(seeds):
        order = plan if index % 2 == 0 else list(reversed(plan))
        for scenario, arm in order:
            path = output / f"{scenario}-{seed}-{arm}.json"
            if path.exists():
                row = json.loads(path.read_text(encoding="utf-8"))
            else:
                row = run(seed, arm, scenario, days)
                messages = row.pop("_messages")
                if messages:
                    (output / "messages").mkdir(exist_ok=True)
                    (output / "messages" / f"{scenario}-{seed}-{arm}.json").write_text(
                        json.dumps(messages, ensure_ascii=False, indent=1),
                        encoding="utf-8",
                    )
                path.write_text(json.dumps(row, indent=2), encoding="utf-8")
            rows.append(row)
            print(json.dumps(row), flush=True)
    return rows


def contrast(rows, scenario, left, right, keys):
    by = {(r["scenario"], r["seed"], r["arm"]): r for r in rows}
    out = []
    for seed in sorted({r["seed"] for r in rows}):
        a, b = by.get((scenario, seed, left)), by.get((scenario, seed, right))
        if a and b:
            out.append(
                {"contrast": f"{left}-{right}", "seed": seed}
                | {f"delta_{k}": round(a[k] - b[k], 4) for k in keys}
            )
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/conformite"))
    parser.add_argument("--arms", nargs="*", default=[])
    parser.add_argument(
        "--b3", action="store_true", help="Scénarios contrastés, règles"
    )
    parser.add_argument("--days", type=int, default=0)
    parser.add_argument("--seeds", type=int, nargs="*")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    seeds = args.seeds or mapping(MATRIX)["seeds"]
    plan = [("divisee", arm) for arm in args.arms]
    if args.b3:
        plan = [("confiance", "A"), ("divisee", "A"), *plan]
    collect(args.output, plan, seeds, args.days)
    # Seuls les fichiers de run (scénario-graine-bras) ; echanges.json vient de B4.
    rows = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(args.output.glob("*-*-*.json"))
    ]
    write_csv(args.output / "summary.csv", rows)
    keys = (
        "consensus_j1_j7",
        "infections",
        "contacts_per_day",
        "accuracy_final",
        "duration_s",
    )
    paired = []
    for left, right in (
        ("P", "A"),
        ("L", "P"),
        ("L", "A"),
        ("Pa", "P"),
        ("H", "G"),
        ("H", "A"),
        ("G", "A"),
        ("J", "O"),
        ("J", "A"),
        ("O", "A"),
        ("J", "L"),
        ("H2", "G"),
        ("H2", "H"),
        ("Pb", "P"),
        ("Pb", "Pa"),
        ("J4", "O"),
        ("J4", "J"),
    ):
        paired += contrast(rows, "divisee", left, right, keys)
    if paired:
        write_csv(args.output / "paired.csv", paired)
        for name in sorted({p["contrast"] for p in paired}):
            part = [p for p in paired if p["contrast"] == name]
            for key in ("delta_consensus_j1_j7", "delta_infections"):
                values = [p[key] for p in part]
                print(f"{name} {key}: médiane {median(values):.3f}, valeurs {values}")


if __name__ == "__main__":
    main()
