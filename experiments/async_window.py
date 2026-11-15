"""Pilote M12 des délais du bulletin jusqu'à 72 heures."""

import asyncio
import json
from dataclasses import replace
from pathlib import Path
from time import perf_counter

from backend.agents.benchmark_m07 import StructuredBenchmark
from backend.agents.decisions import ROUTINE
from backend.agents.scheduler import Request, Scheduler
from backend.api.app import decision_context
from backend.api.session import Live
from backend.config import load_run, mapping
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario
from experiments.analyze import MATRIX, write_csv


async def run(seed, mode, folder):
    run = replace(load_run(Path("configs/runs/baseline.yaml")), seed=seed)
    sim = Baseline(Scenario(run, Path("configs/scenarios/corvale_map.yaml")))
    live = Live(sim, None, folder / f"{seed}-{mode}.sqlite3")
    scheduler = Scheduler(mode)
    agents = {
        "commercant_quartier_bas_01": ("gemma3:1b", 18891),
        "parent_quartier_haut_01": ("gemma3:4b", 18892),
    }
    started = perf_counter()
    try:
        for tick in range(169):
            requests = (
                [
                    Request(
                        decision_context(live, agent),
                        StructuredBenchmark(model, port),
                        tuple(ROUTINE.values()),
                        8,
                    )
                    for agent, (model, port) in agents.items()
                ]
                if tick == 88
                else []
            )
            proposals = await scheduler.collect(
                requests, lambda agent: decision_context(live, agent)
            )
            live.update(advance=True, overrides=proposals)
            if mode == "async" and scheduler.pending:
                await asyncio.sleep(1)
        assert not scheduler.pending and len(scheduler.journal) == 2
        point = live.frame["curve"][-1]
        result = {
            "seed": seed,
            "mode": mode,
            "tick": point["tick"],
            "recipients": point["bulletin_recipients"],
            "restricted_mean_hours": point["bulletin_restricted_mean_hours"],
            "no_response_72h": point["bulletin_no_response_72h"],
            "consensus": point["consensus"],
            "I": point["I"],
            "duration_s": perf_counter() - started,
            "accepted": scheduler.counters.get("accepted", 0),
            "stale": scheduler.counters["stale_decision"],
        }
        (folder / f"{seed}-{mode}.json").write_text(
            json.dumps({"result": result, "journal": scheduler.journal}, indent=2),
            encoding="utf-8",
        )
        return result
    finally:
        await scheduler.close()
        live.repo.close()


async def main():
    folder = Path("results/m12-async-window")
    folder.mkdir(parents=True)
    rows = []
    for index, seed in enumerate(mapping(MATRIX)["seeds"]):
        for mode in ("sync", "async") if index % 2 == 0 else ("async", "sync"):
            result = await run(seed, mode, folder)
            rows.append(result)
            print(result, flush=True)
    write_csv(folder / "summary.csv", rows)


if __name__ == "__main__":
    asyncio.run(main())
