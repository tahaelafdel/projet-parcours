"""Exécute le pilote M12 synchrone–asynchrone apparié."""

import argparse
import asyncio
import json
from pathlib import Path
from time import perf_counter

from backend.agents.temporal_demo import run
from backend.config import mapping
from experiments.analyze import MATRIX, write_csv


async def pilot(output):
    output.mkdir(parents=True)
    config = Path("configs/runs/baseline.yaml")
    rows = []
    for index, seed in enumerate(mapping(MATRIX)["seeds"]):
        order = ("sync", "async") if index % 2 == 0 else ("async", "sync")
        for mode in order:
            started = perf_counter()
            result = await run(config, mode, 1, seed)
            result["duration_s"] = perf_counter() - started
            assert result["tick"] == 97 and result["remaining"] == 0
            assert len(result["journal"]) == 2
            assert all(call["simulated_at"] == 88 for call in result["journal"])
            (output / f"{seed}-{mode}.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            counters = result["counters"]
            rows.append(
                {
                    "seed": seed,
                    "mode": mode,
                    "duration_s": result["duration_s"],
                    "accepted": counters.get("accepted", 0),
                    "stale": counters["stale_decision"],
                    "timeout": counters["timeout"],
                    "invalid": counters.get("invalid", 0),
                    **{key: result["curve"][key] for key in ("S", "E", "I", "R")},
                }
            )
            print(seed, mode, counters, flush=True)
    write_csv(output / "summary.csv", rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    asyncio.run(pilot(parser.parse_args().output))
