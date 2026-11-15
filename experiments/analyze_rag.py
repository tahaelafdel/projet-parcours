"""Analyse appariée de l'ablation RAG M12."""

import json
from pathlib import Path
from statistics import mean, median

from backend.api.session import Replay
from backend.config import mapping
from backend.graphs import narrative
from experiments.analyze import MATRIX, write_csv


def reversal_count(initial_agents, events):
    beliefs = {agent: row["beliefs"].copy() for agent, row in initial_agents.items()}
    previous = {agent: narrative(state) for agent, state in beliefs.items()}
    count = 0
    for event in events:
        if event["kind"] != "belief":
            continue
        agent = event["agent"]
        beliefs[agent].update(event["changes"])
        current = narrative(beliefs[agent])
        if current is not None:
            count += previous[agent] is not None and previous[agent] != current
            previous[agent] = current
    return count, beliefs


def read(folder):
    run = json.loads((folder / "run.json").read_bytes())
    path = folder / "replay.jsonl"
    with path.open(encoding="utf-8") as stream:
        header = json.loads(next(stream))["metadata"]
        rows = [json.loads(line) for line in stream]
    frames = Replay(path).frames
    if len(frames) != 337 or frames[-1]["tick"] != 336:
        raise ValueError("Run incomplet")
    events = [event for row in rows for event in row.get("events", ())]
    calls = [call for row in rows for call in row.get("inference", ())]
    if len(calls) != 504:
        raise ValueError("Nombre de tentatives hybride incorrect")
    if not header["retrieval"] and any(
        json.loads(
            call["evidence"]["prompt"].split("\n", 2)[2].split("<end_of_turn>", 1)[0]
        )["context"]["memories"]
        for call in calls
    ):
        raise ValueError("Un prompt du bras sans retrieval contient des souvenirs")
    count, beliefs = reversal_count(frames[0]["agents"], events)
    for agent, state in beliefs.items():
        expected = frames[-1]["agents"][agent]["beliefs"]
        for key in ("cause_presumee", "gravite_percue", "geste_preconise"):
            if state[key] != expected[key]:
                raise ValueError("Reconstruction des croyances incorrecte")
    coverage = mean(
        sum(
            narrative(agent["beliefs"]) is not None
            for agent in frame["agents"].values()
        )
        / len(frame["agents"])
        for frame in frames
        if frame["tick"] in range(24, 337, 24)
    )
    tokens = [
        call["evidence"]["input_tokens"] + call["evidence"]["output_tokens"]
        for call in calls
        if {"input_tokens", "output_tokens"} <= call.get("evidence", {}).keys()
    ]
    return header, {
        "seed": header["seed"],
        "retrieval": header["retrieval"],
        "eligible": run["eligible"],
        "reversals": count,
        "reversals_per_resident_day": count / (60 * 14),
        "coverage_mean": coverage,
        "attempts": len(calls),
        "applied": sum(run["applied"].values()),
        "duration_s": run["duration_s"],
        "observed_tokens": sum(tokens),
        "calls_with_tokens": len(tokens),
    }


def main():
    root = Path("results/m12-rag")
    rows, pairs = [], []
    cohort = None
    for seed in mapping(MATRIX)["seeds"]:
        paths = [root / f"{seed}-{name}" for name in ("with", "without")]
        if not all((path / "run.json").exists() for path in paths):
            continue
        (a_meta, a), (b_meta, b) = (read(path) for path in paths)
        for key in (
            "seed",
            "scenario",
            "profiles",
            "models",
            "corpus",
            "code_sha256",
            "experiment_sha256",
        ):
            if a_meta[key] != b_meta[key]:
                raise ValueError(f"Différence de provenance : {key}")
        if a_meta["retrieval"] is not True or b_meta["retrieval"] is not False:
            raise ValueError("Affectation des bras incorrecte")
        fingerprint = {
            key: a_meta[key]
            for key in (
                "models",
                "profiles",
                "code_sha256",
                "experiment_sha256",
            )
        }
        if cohort is not None and cohort != fingerprint:
            raise ValueError("Provenance différente entre graines")
        cohort = fingerprint
        rows.extend((a, b))
        coverage_delta = a["coverage_mean"] - b["coverage_mean"]
        reversal_delta = (
            a["reversals_per_resident_day"] - b["reversals_per_resident_day"]
        )
        pairs.append(
            {
                "seed": seed,
                "eligible": a["eligible"] and b["eligible"],
                "delta_reversals": reversal_delta,
                "delta_coverage": coverage_delta,
                "supports_h4": reversal_delta < 0 and coverage_delta > -0.05,
            }
        )
    if not rows:
        raise ValueError("Aucune paire terminée")
    write_csv(root / "summary.csv", rows)
    write_csv(root / "paired.csv", pairs)
    eligible = [row for row in pairs if row["eligible"]]
    verdict = (
        "non évaluable"
        if len(eligible) < 5
        else (
            "soutenue descriptivement"
            if sum(row["supports_h4"] for row in eligible) >= 4
            else "non soutenue"
        )
    )
    print(f"H4 {verdict} : {len(eligible)}/5 paires admissibles")
    for key in ("delta_reversals", "delta_coverage"):
        values = [row[key] for row in eligible]
        if values:
            print(key, "médiane", median(values), "étendue", (min(values), max(values)))


if __name__ == "__main__":
    main()
