"""Analyse descriptive appariée M12 : hybride Gemma (B) contre hybride OpenJEV."""

import json
from collections import Counter
from pathlib import Path
from statistics import mean, median, stdev

from backend.api.session import Replay
from backend.config import mapping
from experiments.analyze import MATRIX, write_csv

GEMMA = Path("results/m12-rag")
OPENJEV = Path("results/m12-openjev")


def read(folder):
    run = json.loads((folder / "run.json").read_bytes())
    path = folder / "replay.jsonl"
    with path.open(encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream][1:]
    frames = Replay(path).frames
    if len(frames) != 337 or frames[-1]["tick"] != 336:
        raise ValueError(f"Run incomplet : {folder}")
    calls = [call for row in rows for call in row.get("inference", ())]
    if len(calls) != 504:
        raise ValueError(f"Nombre d'appels inattendu : {folder}")
    last = frames[-1]
    curve = {point["tick"]: point for point in last["curve"]}
    end = curve[336]
    applied = sum(run["applied"].values())
    actions = {(c["simulated_at"], c["agent"]): c["action"] for c in calls}
    summary = {
        "applied": applied,
        "fallbacks": 504 - applied,
        "incidents": json.dumps(
            dict(Counter(c["status"] for c in calls if c["status"] != "accepted")),
            sort_keys=True,
        ),
        "median_call_ms": median(c["elapsed_ms"] for c in calls),
        "duration_s": run["duration_s"],
        "consensus_j1_j7": mean(curve[t]["consensus"] for t in range(24, 169, 24)),
        "accuracy_final": end["accuracy"],
        "infections": len(last["agents"]) - end["S"],
        "contacts_per_day": end["contacts_per_day"],
        "distinct_actions": len(set(actions.values())),
    }
    return summary, actions


def main():
    rows, pairs = [], []
    for seed in mapping(MATRIX)["seeds"]:
        gemma, openjev = GEMMA / f"{seed}-with", OPENJEV / f"{seed}-openjev"
        if not (openjev / "run.json").is_file():
            continue
        a, a_actions = read(gemma)
        b, b_actions = read(openjev)
        rows += [
            {"seed": seed, "arm": "B_gemma", **a},
            {"seed": seed, "arm": "B_openjev", **b},
        ]
        same = sum(a_actions[k] == b_actions[k] for k in a_actions)
        pairs.append(
            {
                "seed": seed,
                "delta_applied": b["applied"] - a["applied"],
                "delta_consensus_j1_j7": b["consensus_j1_j7"] - a["consensus_j1_j7"],
                "delta_infections": b["infections"] - a["infections"],
                "delta_contacts_per_day": b["contacts_per_day"] - a["contacts_per_day"],
                "delta_duration_s": b["duration_s"] - a["duration_s"],
                "same_action_share": same / len(a_actions),
            }
        )
    if not rows:
        raise ValueError("Aucune paire terminée")
    write_csv(OPENJEV / "summary.csv", rows)
    write_csv(OPENJEV / "paired.csv", pairs)
    for key in pairs[0]:
        if key != "seed":
            values = [pair[key] for pair in pairs]
            spread = stdev(values) if len(values) > 1 else float("nan")
            print(
                f"{key}: moyenne {mean(values):.4g}, écart-type {spread:.4g}, "
                f"médiane {median(values):.4g}, étendue {min(values):.4g} à {max(values):.4g}"
            )


if __name__ == "__main__":
    main()
