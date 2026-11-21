"""Régénère la synthèse M12 à partir des journaux scellés."""

import argparse
import csv
import json
from pathlib import Path
from statistics import mean, stdev

from backend.api.session import Replay
from backend.config import mapping

MATRIX = Path("configs/scenarios/matrice_m00.yaml")
CONDITIONS = {"A": 4, "A_bulletin_tot": 2}


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        # Union des colonnes : certains bras ajoutent des mesures (OpenJEV + rédacteur).
        fields = list(dict.fromkeys(k for row in rows for k in row))
        writer = csv.DictWriter(stream, fields, restval="")
        writer.writeheader()
        writer.writerows(rows)


def analyze(output):
    rows = []
    pairs = []
    for seed in mapping(MATRIX)["seeds"]:
        pair = []
        for condition, day in CONDITIONS.items():
            folder = output / "runs" / f"{condition}-{seed}"
            provenance = json.loads((folder / "run.json").read_bytes())
            journal = folder / "replay.jsonl"
            with journal.open(encoding="utf-8") as stream:
                metadata = json.loads(next(stream))["metadata"]
            bulletin = next(
                event
                for event in metadata["scenario"]["events"]
                if event["id"] == "bulletin_dispensaire"
            )
            final = Replay(journal).frames[-1]
            curve = {point["tick"]: point for point in final["curve"]}
            end = curve[336]
            assert metadata["seed"] == seed and bulletin["day"] == day
            row = {
                "seed": seed,
                "condition": condition,
                "accuracy_j5_j7": mean(curve[t]["accuracy"] for t in (120, 144, 168)),
                "contacts_j5_j7": curve[168]["contacts"] - curve[96]["contacts"],
                "consensus_final": end["consensus"],
                "accuracy_final": end["accuracy"],
                "infections": len(final["agents"]) - end["S"],
                "contacts_per_day": end["contacts_per_day"],
                "duration_s": provenance["duration_s"],
                "llm_calls": 0,
                "llm_latency_ms": None,
                "llm_incidents": 0,
                "energy_kwh": None,
            }
            pair.append(row)
            rows.append(row)
        control, treatment = pair
        accuracy = treatment["accuracy_j5_j7"] - control["accuracy_j5_j7"]
        contacts = treatment["contacts_j5_j7"] - control["contacts_j5_j7"]
        pairs.append(
            {
                "seed": seed,
                "delta_accuracy": accuracy,
                "delta_contacts": contacts,
                "delta_infections": treatment["infections"] - control["infections"],
                "supports_h1": accuracy > 0 and contacts < 0,
            }
        )
    write_csv(output / "summary.csv", rows)
    write_csv(output / "paired.csv", pairs)
    dispersion = []
    for condition in CONDITIONS:
        group = [row for row in rows if row["condition"] == condition]
        for metric in rows[0].keys() - {
            "seed",
            "condition",
            "llm_latency_ms",
            "energy_kwh",
        }:
            values = [row[metric] for row in group]
            dispersion.append(
                {
                    "condition": condition,
                    "metric": metric,
                    "n": len(values),
                    "mean": mean(values),
                    "sample_sd": stdev(values),
                    "minimum": min(values),
                    "maximum": max(values),
                }
            )
    write_csv(
        output / "dispersion.csv",
        sorted(dispersion, key=lambda row: (row["condition"], row["metric"])),
    )
    print(f"H1 : {sum(row['supports_h1'] for row in pairs)}/{len(pairs)} paires")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results"))
    analyze(parser.parse_args().output)
