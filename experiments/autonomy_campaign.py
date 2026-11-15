"""Campagne d'autonomie : règles (A), Phi-4 action seule (P), Phi-4 autonome (Q).

Plan : docs/experiment_autonomie.md. Un serveur llama.cpp CUDA de Phi-4 mini doit
écouter sur le port de configs/models/gpu.yaml (18903) pour les bras P et Q.
"""

import argparse
import asyncio
import json
import tempfile
from collections import Counter
from dataclasses import replace
from pathlib import Path
from statistics import mean, median
from time import perf_counter

from backend.agents.chat_model import ChatDecision
from backend.agents.scheduler import Scheduler
from backend.api.app import GPU_CONFIG, openjev_agents, openjev_step
from backend.api.session import Live
from backend.config import load_run, mapping
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario
from experiments.analyze import MATRIX, write_csv

MODEL = "phi4-mini"
SHARE = 18


def run(seed, arm, days):
    config = load_run(Path("configs/runs/baseline.yaml"))
    run_config = replace(config, seed=seed)
    if days:
        run_config = replace(
            run_config,
            scenario=run_config.scenario
            | {"clock": run_config.scenario["clock"] | {"days": days}},
        )
    sim = Baseline(Scenario(run_config, Path("configs/scenarios/corvale_map.yaml")))
    started = perf_counter()
    counts = Counter()
    with tempfile.TemporaryDirectory() as folder:
        live = Live(sim, None, Path(folder) / "memoire.sqlite3")
        live.paused = False
        agents = []
        if arm != "A":
            agents = openjev_agents(sim.world.residents, SHARE)
            live.assigned = dict.fromkeys(agents, MODEL)
            model = mapping(GPU_CONFIG)["models"][MODEL]
            provider = ChatDecision(MODEL, model["port"], model["sha256"])
        try:
            for _ in range(live.end):
                overrides = {}
                if (
                    agents
                    and sim.clock.tick % 24 in sim.data["clock"]["decision_hours"]
                ):
                    scheduler = Scheduler("sync")
                    overrides = asyncio.run(
                        openjev_step(
                            live, scheduler, provider, agents, autonomy=arm == "Q"
                        )
                    )
                    counts.update(row["status"] for row in scheduler.journal)
                live.update(advance=True, overrides=overrides)
                if overrides:
                    for agent in overrides:
                        choix = live.decisions.get(agent, {}).get("choix", {})
                        counts.update(f"choix_{key}" for key in choix)
            frame = live.frame
        finally:
            live.repo.close()
    curve = {point["tick"]: point for point in frame["curve"]}
    end = curve[max(curve)]
    if max(curve) != live.end:
        raise RuntimeError(f"Run incomplet : {max(curve)} pas")
    population = len(frame["agents"])
    window = [t for t in range(24, min(169, live.end + 1), 24) if t in curve]
    attempts = sum(v for k, v in counts.items() if not k.startswith("choix_"))
    return {
        "seed": seed,
        "arm": arm,
        "ticks": max(curve),
        "consensus_j1_j7": mean(curve[t]["consensus"] for t in window),
        "consensus_final": end["consensus"],
        "accuracy_final": end.get("accuracy"),
        "infections": population - end["S"],
        "contacts_per_day": end.get("contacts_per_day"),
        "emergence": end.get("emergence"),
        "precautions_final": end.get("precautions"),
        "model_attempts": attempts,
        "model_applied": counts["accepted"],
        "beliefs_changed": counts["choix_croyance"],
        "beliefs_refused": counts["choix_croyance_refusee"],
        "warnings_sent": counts["choix_prevenu"],
        "warnings_refused": counts["choix_prevenu_refuse"],
        "places_chosen": counts["choix_lieu"],
        "places_refused": counts["choix_lieu_refuse"],
        "duration_s": round(perf_counter() - started, 1),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/autonomie"))
    parser.add_argument("--days", type=int, default=0, help="Pilote : jours simulés")
    parser.add_argument("--seeds", type=int, nargs="*")
    parser.add_argument("--arms", nargs="*", default=["A", "P", "Q"])
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    seeds = args.seeds or mapping(MATRIX)["seeds"]
    rows = []
    for index, seed in enumerate(seeds):
        order = args.arms if index % 2 == 0 else list(reversed(args.arms))
        for arm in order:
            path = args.output / f"{seed}-{arm}.json"
            if path.exists():
                row = json.loads(path.read_text(encoding="utf-8"))
            else:
                row = run(seed, arm, args.days)
                path.write_text(json.dumps(row, indent=2), encoding="utf-8")
            rows.append(row)
            print(json.dumps(row), flush=True)
    write_csv(args.output / "summary.csv", rows)
    paired = []
    by = {(r["seed"], r["arm"]): r for r in rows}
    for seed in seeds:
        for left, right in (("Q", "P"), ("Q", "A"), ("P", "A")):
            if (seed, left) in by and (seed, right) in by:
                a, b = by[(seed, left)], by[(seed, right)]
                paired.append(
                    {
                        "seed": seed,
                        "contrast": f"{left}-{right}",
                        "delta_consensus_j1_j7": a["consensus_j1_j7"]
                        - b["consensus_j1_j7"],
                        "delta_infections": a["infections"] - b["infections"],
                        "delta_contacts_per_day": a["contacts_per_day"]
                        - b["contacts_per_day"],
                        "delta_accuracy_final": (a["accuracy_final"] or 0)
                        - (b["accuracy_final"] or 0),
                    }
                )
    write_csv(args.output / "paired.csv", paired)
    for contrast in ("Q-P", "Q-A", "P-A"):
        part = [p for p in paired if p["contrast"] == contrast]
        if not part:
            continue
        for key in ("delta_consensus_j1_j7", "delta_infections"):
            values = [p[key] for p in part]
            print(
                f"{contrast} {key}: médiane {median(values):.3f}, "
                f"étendue {min(values):.3f} à {max(values):.3f}, valeurs {[round(v, 3) for v in values]}"
            )


if __name__ == "__main__":
    main()
