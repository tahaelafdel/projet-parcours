"""Calcule les délais réception Kafka vers projection pour les KPI."""

import sqlite3
from datetime import datetime
from pathlib import Path
from statistics import median

from experiments.analyze import write_csv


def main():
    root = Path("results/m13-kafka")
    rows = []
    for population in (20, 60, 120):
        with sqlite3.connect(root / f"projection-{population}.sqlite3") as db:
            timings = [
                (
                    datetime.fromisoformat(end) - datetime.fromisoformat(start)
                ).total_seconds()
                * 1000
                for start, end in db.execute(
                    "SELECT kafka_received_at, projected_at FROM metric_timings"
                )
            ]
        if len(timings) != 337 or min(timings) < 0:
            raise ValueError("Horodatages KPI incomplets ou incohérents")
        timings.sort()
        rows.append(
            {
                "population": population,
                "metrics": len(timings),
                "median_ms": median(timings),
                "p95_ms": timings[int(0.95 * (len(timings) - 1))],
            }
        )
    write_csv(root / "timings.csv", rows)
    print(rows)


if __name__ == "__main__":
    main()
