"""Qualification CLI de l'ordonnanceur sur Corvale."""

import argparse
import asyncio
import json
from dataclasses import replace
from pathlib import Path

from ..config import load_run
from ..simulation.baseline import Baseline, decision_reason
from ..simulation.world import Scenario
from .decisions import Action, world_context
from .benchmark_m07 import StructuredBenchmark
from .scheduler import Request, Scheduler


async def run(config, mode, interval, seed=None):
    settings = load_run(config)
    if seed is not None:
        settings = replace(settings, seed=seed)
    sim = Baseline(Scenario(settings, Path("configs/scenarios/corvale_map.yaml")))
    scheduler = Scheduler(mode or settings.mode)
    profiles = {
        "commercant_quartier_bas_01": ("gemma3:1b", 18891),
        "parent_quartier_haut_01": ("gemma3:4b", 18892),
    }
    while sim.clock.tick < 88:
        list(sim.step())

    def snapshot(agent):
        r = sim.world.residents[agent]
        return world_context(
            sim, r, decision_reason(r)[0], ("Bulletin public publié à 81 h.",)
        )

    allowed = (Action.FOLLOW_ROUTINE, Action.REDUCE_CONTACTS, Action.STAY_HOME)
    try:
        for tick in range(88, 97):
            requests = (
                [
                    Request(
                        snapshot(agent), StructuredBenchmark(model, port), allowed, 8
                    )
                    for agent, (model, port) in profiles.items()
                ]
                if tick == 88
                else []
            )
            proposals = await scheduler.collect(requests, snapshot)
            list(sim.step(overrides=proposals))
            if scheduler.pending:
                await asyncio.sleep(interval)
        return {
            "mode": scheduler.mode,
            "seed": settings.seed,
            "interval_seconds": interval,
            "tick": sim.clock.tick,
            "counters": dict(scheduler.counters),
            "journal": scheduler.journal,
            "curve": sim.curve_point(),
            "remaining": len(scheduler.pending),
        }
    finally:
        await scheduler.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=Path("configs/runs/baseline.yaml")
    )
    parser.add_argument("--mode", choices=("sync", "async"))
    args = parser.parse_args()
    print(json.dumps(asyncio.run(run(args.config, args.mode, 1)), indent=2))


if __name__ == "__main__":
    main()
