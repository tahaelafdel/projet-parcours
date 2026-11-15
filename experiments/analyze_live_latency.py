"""Calcule les délais depuis les événements vers la projection KPI du même pas."""

import json
import argparse
import sqlite3
from datetime import datetime
from pathlib import Path
from statistics import median

from experiments.analyze import write_csv


def main(root):
    results = []
    for population in (20, 60, 120):
        folder = root / str(population)
        with sqlite3.connect(folder / "projection.sqlite3") as db:
            projected = dict(
                db.execute("SELECT event_id, projected_at FROM metric_timings")
            )
        delays = []
        pending = []
        metrics = 0
        with sqlite3.connect(folder / "source.sqlite3") as db:
            for kind, body in db.execute("SELECT kind, body FROM events ORDER BY seq"):
                event = json.loads(body)
                if kind == "metric":
                    metrics += 1
                    end = datetime.fromisoformat(projected[event["event_id"]])
                    delays.extend(
                        (end - start).total_seconds() * 1000 for start in pending
                    )
                    pending.clear()
                else:
                    pending.append(datetime.fromisoformat(event["processed_at"]))
        if metrics != 337 or pending or not delays or min(delays) < 0:
            raise ValueError("Séquence d'événements ou horodatage incohérent")
        delays.sort()
        results.append(
            {
                "population": population,
                "events": len(delays),
                "metrics": metrics,
                "median_ms": median(delays),
                "p95_ms": delays[int(0.95 * (len(delays) - 1))],
                "max_ms": delays[-1],
            }
        )
    write_csv(root / "event_to_metric.csv", results)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=Path("results/m13-latency-final")
    )
    main(parser.parse_args().output)
