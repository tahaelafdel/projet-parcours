"""Mesure de coût hors inférence avec le moteur historique, sans campagne M00."""

import argparse
import asyncio
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory


async def main(legacy, output):
    sys.path[:0] = [str(legacy.absolute()), str((legacy / ".test-deps").absolute())]
    os.environ["ENABLE_CODECARBON"] = "false"
    from backend.engine import Simulation
    from backend.models import RunConfig
    from backend.storage import Store
    from backend.transport import EventBus

    rows = []
    for seed in (4207, 7301, 16033):
        with TemporaryDirectory(dir=output.parent) as temp:
            start = time.perf_counter()
            store = Store(str(Path(temp) / "measure.sqlite3"))
            bus = EventBus(store, "")
            try:
                await bus.start()
                cfg = RunConfig(
                    population=60,
                    seed=seed,
                    policy="rules",
                    mode="sync",
                    world_layout="district",
                    start_hour=0,
                    alert_hour=81,
                    duration_hours=336,
                    decision_interval=8,
                    max_calls=0,
                )
                sim = Simulation(cfg, store, bus)
                await sim.run(realtime=False)
                frame = store.latest_frame(sim.id)
                assert sim.status == "completed" and frame["resources"]["calls"] == 0
            finally:
                await bus.close()
                store.db.close()
            elapsed = time.perf_counter() - start
            rows.append(
                {
                    "seed": seed,
                    "seconds": elapsed,
                    "run_id": sim.id,
                    "inference_calls": 0,
                }
            )
            print(f"{seed}: {elapsed:.3f} s", flush=True)
    inputs = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (legacy / "backend").glob("*.py")
        if not p.name.startswith("test_")
    }
    output.write_text(
        json.dumps(
            {
                "runs": rows,
                "source_sha256": inputs,
                "config_template": cfg.model_dump(exclude={"seed"}),
                "pacing": False,
                "transport": "memory",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("legacy", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    asyncio.run(main(args.legacy, args.output))
