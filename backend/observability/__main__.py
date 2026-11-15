"""Mesure un run apparié de Corvale et exporte les coûts par run."""

import argparse
import asyncio
import csv
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from backend.api.sample import record
from backend.api.session import Replay
from backend.replay import digest


def append(path, row):
    with path.open("a+", newline="", encoding="utf-8") as stream:
        stream.seek(0)
        header = next(csv.reader(stream), None)
        if header is not None and header != list(row):
            raise ValueError(f"Colonnes incompatibles dans {path}")
        stream.seek(0, 2)
        writer = csv.DictWriter(stream, row.keys())
        if stream.tell() == 0:
            writer.writeheader()
        writer.writerow(row)


def usage(calls, field):
    values = [call.get("evidence", {}).get(field) for call in calls]
    known = [value for value in values if value is not None]
    return sum(known) if known or not calls else None, len(known)


def measure(policy, output, country):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as directory:
        folder = Path(directory).absolute()
        journal = folder / "run.jsonl"
        tracker = None
        if country:
            from codecarbon import OfflineEmissionsTracker

            tracker = OfflineEmissionsTracker(
                country_iso_code=country,
                tracking_mode="machine",
                measure_power_secs=1,
                pue=1.0,
                save_to_api=False,
                output_dir=str(folder),
                output_file="emissions.csv",
                log_level="info",
            )
            tracker.start()
        started = perf_counter()
        try:
            originals = asyncio.run(
                record(
                    journal,
                    folder / "memory.sqlite3",
                    policy in {"episode", "scheduled", "all_large"},
                    require_episode=policy != "scheduled",
                    verify_models=False,
                    reduced=policy in {"rules_reduced", "all_large"},
                    all_large=policy == "all_large",
                )
            )
            duration = perf_counter() - started
        finally:
            if tracker:
                tracker.stop()
        replay = Replay(journal)
        assert originals == [digest(frame) for frame in replay.frames]
        last = replay.frames[-1]
        run_id = last["session"]
        with journal.open(encoding="utf-8") as stream:
            rows = [json.loads(line) for line in stream]
        calls = [call for row in rows for call in row.get("inference", [])]
        assert all(call["elapsed_ms"] >= 0 for call in calls)
        assert all(
            call["evidence"].get("model_sha256") and call["evidence"].get("model")
            for call in calls
        )
        applied = sum(
            event["kind"] == "validation" and event["status"] == "accepted"
            for row in rows
            for event in row.get("events", [])
        )
        if policy == "all_large":
            expected = {
                (agent, tick)
                for agent in last["agents"]
                for tick in rows[0]["metadata"]["scenario"]["clock"]["decision_hours"]
            }
            actual = {(call["agent"], call["simulated_at"]) for call in calls}
            if (
                actual != expected
                or len(calls) != len(expected)
                or any(call["evidence"]["model"] != "gemma3:4b" for call in calls)
            ):
                raise RuntimeError("Couverture Gemma 4B incomplète")
        input_tokens, known_input = usage(calls, "input_tokens")
        output_tokens, known_output = usage(calls, "output_tokens")
        total_tokens = (
            input_tokens + output_tokens
            if known_input == known_output == len(calls)
            else None
        )
        carbon = {}
        if tracker:
            with (folder / "emissions.csv").open(
                newline="", encoding="utf-8"
            ) as stream:
                carbon = next(csv.DictReader(stream))
        energy = float(carbon["energy_consumed"]) if carbon else None
        grams = float(carbon["emissions"]) * 1000 if carbon else None
        if carbon and (energy <= 0 or grams <= 0):
            raise RuntimeError("CodeCarbon n'a pas fourni une estimation positive")
        append(
            output / "carbon.csv",
            {
                "run_id": run_id,
                "policy": policy,
                "status": "estimated" if carbon else "unmeasured",
                "energy_kwh": energy,
                "emissions_gco2eq": grams,
                "cpu_kwh": carbon.get("cpu_energy"),
                "gpu_kwh": carbon.get("gpu_energy"),
                "ram_kwh": carbon.get("ram_energy"),
                "codecarbon": carbon.get("codecarbon_version"),
                "cpu_model": carbon.get("cpu_model"),
                "gpu_model": carbon.get("gpu_model"),
                "country": carbon.get("country_iso_code"),
                "region": carbon.get("region"),
                "intensity_gco2eq_kwh": grams / energy if energy else None,
                "tracking_mode": carbon.get("tracking_mode"),
                "measure_power_secs": 1 if carbon else None,
                "pue": carbon.get("pue"),
            },
        )
        final_accuracy = last["curve"][-1]["accuracy"]
        peak = max(point["I"] for point in last["curve"])
        baseline = None
        costs = output / "costs.csv"
        if policy not in {"rules", "rules_reduced"} and costs.exists():
            with costs.open(newline="", encoding="utf-8") as stream:
                baseline = next(
                    (
                        row
                        for row in csv.DictReader(stream)
                        if row["policy"] in {"rules", "rules_reduced"}
                        and int(row["seed"]) == rows[0]["metadata"]["seed"]
                        and int(row["population"]) == len(last["agents"])
                        and int(row["ticks"]) == last["tick"]
                    ),
                    None,
                )
        gain = final_accuracy - float(baseline["final_accuracy"]) if baseline else None
        append(
            costs,
            {
                "run_id": run_id,
                "policy": policy,
                "seed": rows[0]["metadata"]["seed"],
                "population": len(last["agents"]),
                "ticks": last["tick"],
                "duration_s": duration,
                "calls": len(calls),
                "validated_llm": applied,
                "rejected": len(calls) - applied,
                "timeouts": sum(call["status"] == "timeout" for call in calls),
                "input_tokens_known": input_tokens,
                "output_tokens_known": output_tokens,
                "calls_with_input_tokens": known_input,
                "calls_with_output_tokens": known_output,
                "median_latency_ms": median(call["elapsed_ms"] for call in calls)
                if calls
                else None,
                "tokens_per_validated_decision": total_tokens / applied
                if applied and total_tokens is not None
                else None,
                "machine_j_per_validated_decision": energy * 3_600_000 / applied
                if applied and energy is not None
                else None,
                "peak_I": peak,
                "final_accuracy": final_accuracy,
                "final_precautions": last["curve"][-1]["precautions"],
                "baseline_run_id": baseline["run_id"] if baseline else None,
                "delta_final_accuracy": gain,
                "extra_seconds_per_accuracy_point": (
                    (duration - float(baseline["duration_s"])) / (100 * gain)
                    if gain is not None and gain > 0
                    else None
                ),
            },
        )
        with (output / f"{run_id}.calls.jsonl").open("x", encoding="utf-8") as stream:
            for call in calls:
                evidence = call.get("evidence", {})
                stream.write(
                    json.dumps(
                        {key: value for key, value in call.items() if key != "evidence"}
                        | {
                            key: evidence.get(key)
                            for key in (
                                "model",
                                "model_sha256",
                                "input_tokens",
                                "output_tokens",
                            )
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
        print(f"M11 {policy}: {run_id}, {len(calls)} appels, {duration:.2f} s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "policy",
        nargs="+",
        choices=("rules", "episode", "scheduled", "rules_reduced", "all_large"),
    )
    parser.add_argument("--output", type=Path, default=Path("results"))
    parser.add_argument("--country", help="Code ISO alpha-3 pour CodeCarbon hors ligne")
    args = parser.parse_args()
    for policy in args.policy:
        measure(policy, args.output, args.country)
