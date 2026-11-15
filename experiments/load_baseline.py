"""Mesure la baseline locale sur plusieurs tailles de population."""

import argparse
import csv
import json
import subprocess
import sys
import time
from pathlib import Path

import psutil


def measure(population, output):
    folder = output / f"n{population}"
    folder.mkdir(parents=True)
    command = [
        sys.executable,
        "-B",
        "-m",
        "backend",
        "baseline",
        "--population",
        str(population),
        "--database",
        str(folder / "events.sqlite3"),
        "--output",
        str(folder / "run"),
    ]
    started = time.perf_counter()
    with subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    ) as child:
        process = psutil.Process(child.pid)
        peak = 0
        while child.poll() is None:
            try:
                processes = [process, *process.children(recursive=True)]
                peak = max(
                    peak, sum(p.memory_info().rss for p in processes if p.is_running())
                )
            except psutil.Error:
                pass
            time.sleep(0.02)
        stdout, stderr = child.communicate()
        if child.returncode:
            raise RuntimeError(stderr.decode(errors="replace"))
    elapsed = time.perf_counter() - started
    result = json.loads(stdout)
    if result["population"] != population or result["ticks"] != 336:
        raise ValueError("Run incomplet ou population incorrecte")
    return {
        "population": population,
        "seed": result["seed"],
        "ticks": result["ticks"],
        "events": result["events"],
        "duration_s": elapsed,
        "events_per_s": result["events"] / elapsed,
        "peak_rss_mib": peak / 1048576,
        "database_bytes": (folder / "events.sqlite3").stat().st_size,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    rows = [measure(population, args.output) for population in (20, 60, 120)]
    with (args.output / "baseline.csv").open(
        "x", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.DictWriter(stream, rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(rows, indent=2))
