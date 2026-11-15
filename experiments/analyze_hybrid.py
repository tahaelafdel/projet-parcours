"""Compare les journaux M12 A et B par graine."""

import argparse
import json
from collections import Counter
from pathlib import Path
from statistics import mean, median, stdev

from backend.api.session import Replay
from backend.config import mapping
from experiments.analyze import MATRIX, write_csv


def read(folder):
    run = json.loads((folder / "run.json").read_bytes())
    journal = folder / "replay.jsonl"
    with journal.open(encoding="utf-8") as stream:
        meta = json.loads(next(stream))["metadata"]
        calls, decisions = [], Counter()
        for line in stream:
            row = json.loads(line)
            calls.extend(row.get("inference", ()))
            decisions.update(
                event["action"]
                for event in row.get("events", ())
                if event["kind"] == "decision"
            )
    last = Replay(journal).frames[-1]
    curve = {point["tick"]: point for point in last["curve"]}
    assert last["tick"] == 336
    end = curve[336]
    incidents = Counter(
        call["status"] for call in calls if call["status"] != "accepted"
    )
    attempts = Counter(call.get("evidence", {}).get("model") for call in calls)
    if folder.name.startswith("B-"):
        assert attempts == {"gemma3:1b": 336, "gemma3:4b": 168}
        allocation = meta["profiles"]
        expected = {
            (tick, agent)
            for tick in range(336)
            if tick % 24 in meta["scenario"]["clock"]["decision_hours"]
            for agent, size in allocation.items()
            if size != "rule"
        }
        actual = {(call["simulated_at"], call["agent"]) for call in calls}
        assert actual == expected and len(calls) == len(expected)
    tokens = [
        call["evidence"]["input_tokens"] + call["evidence"]["output_tokens"]
        for call in calls
        if {"input_tokens", "output_tokens"} <= call.get("evidence", {}).keys()
    ]
    applied = sum(run.get("applied", {}).values())
    return meta, {
        "seed": meta["seed"],
        "condition": folder.name.split("-")[0],
        "eligible": run.get("eligible", True),
        "consensus_j1_j7": mean(curve[t]["consensus"] for t in range(24, 169, 24)),
        "consensus_final": end["consensus"],
        "accuracy_final": end["accuracy"],
        "infections": len(last["agents"]) - end["S"],
        "contacts_per_day": end["contacts_per_day"],
        "emergence": end["emergence"],
        "distinct_actions": len(decisions),
        "duration_s": run["duration_s"],
        "llm_attempts": len(calls),
        "llm_applied": applied,
        "llm_fallbacks": len(calls) - applied,
        "llm_incidents": json.dumps(incidents, sort_keys=True),
        "llm_median_ms": median(call["elapsed_ms"] for call in calls)
        if calls
        else None,
        "observed_tokens": sum(tokens),
        "calls_with_tokens": len(tokens),
        "energy_kwh": None,
    }


def analyze(output):
    rows, pairs = [], []
    seeds = mapping(MATRIX)["seeds"]
    cohort = None
    for seed in seeds:
        folder = output / "runs"
        if not (folder / f"B-{seed}" / "run.json").is_file():
            continue
        a_meta, a = read(folder / f"A-{seed}")
        b_meta, b = read(folder / f"B-{seed}")
        for key in ("seed", "scenario", "map_configuration", "corpus", "code_sha256"):
            if a_meta[key] != b_meta[key]:
                raise ValueError(f"Paire {seed}: divergence dans {key}")
        fingerprint = {
            key: b_meta[key]
            for key in (
                "commit",
                "models",
                "profiles",
                "experiment_sha256",
                "code_sha256",
            )
        }
        if cohort is not None and cohort != fingerprint:
            raise ValueError(f"Paire {seed}: provenance hybride différente")
        cohort = fingerprint
        rows.extend((a, b))
        pairs.append(
            {
                "seed": seed,
                "eligible": b["eligible"],
                "delta_consensus_j1_j7": b["consensus_j1_j7"] - a["consensus_j1_j7"],
                "delta_infections": b["infections"] - a["infections"],
                "emergence_A": a["emergence"],
                "emergence_B": b["emergence"],
            }
        )
    if not pairs:
        raise ValueError("Aucune paire hybride scellée")
    write_csv(output / "hybrid_summary.csv", rows)
    write_csv(output / "hybrid_paired.csv", pairs)
    dispersion = []
    for condition in ("A", "B"):
        for key in rows[0]:
            values = [
                row[key]
                for row in rows
                if row["condition"] == condition
                and row["eligible"]
                and type(row[key]) in (int, float)
            ]
            if key != "seed" and values:
                dispersion.append(
                    {
                        "condition": condition,
                        "metric": key,
                        "n": len(values),
                        "mean": mean(values),
                        "sample_sd": stdev(values) if len(values) > 1 else None,
                        "median": median(values),
                        "min": min(values),
                        "max": max(values),
                    }
                )
    write_csv(output / "hybrid_dispersion.csv", dispersion)
    deltas = [pair["delta_consensus_j1_j7"] for pair in pairs if pair["eligible"]]
    support = max(
        sum(delta >= 0.05 for delta in deltas), sum(delta <= -0.05 for delta in deltas)
    )
    verdict = (
        "non évaluable"
        if len(deltas) < len(seeds)
        else "soutenue descriptivement"
        if support >= 4
        else "non soutenue"
    )
    print(
        f"H3 {verdict} : {len(deltas)}/{len(seeds)} paires admissibles, "
        f"{support} au seuil dans un même sens"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results"))
    analyze(parser.parse_args().output)
