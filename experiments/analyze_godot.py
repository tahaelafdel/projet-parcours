"""Recalcule les délais KPI des traces Godot M13."""

import json
from datetime import datetime
from pathlib import Path
from statistics import median

from experiments.analyze import write_csv


def main():
    root = Path("results/m13-godot-final")
    results = []
    for population in (20, 60, 120):
        rows = json.loads((root / str(population) / "godot.json").read_bytes())
        if [int(row["payload"]["tick"]) for row in rows] != list(range(337)):
            raise ValueError("Séquence KPI incomplète")
        delays = {}
        for field in ("kafka_received_at", "projected_at"):
            values = sorted(
                (
                    row["godot_received_epoch"]
                    - datetime.fromisoformat(row[field]).timestamp()
                )
                * 1000
                for row in rows
            )
            if values[0] < -5:
                raise ValueError("Horodatages incohérents")
            delays[field] = values
        results.append(
            {
                "population": population,
                "metrics": len(rows),
                "kafka_to_godot_median_ms": median(delays["kafka_received_at"]),
                "kafka_to_godot_p95_ms": delays["kafka_received_at"][319],
                "projection_to_godot_median_ms": median(delays["projected_at"]),
                "projection_to_godot_p95_ms": delays["projected_at"][319],
            }
        )
    write_csv(root / "analysis.csv", results)
    print(results)


if __name__ == "__main__":
    main()
