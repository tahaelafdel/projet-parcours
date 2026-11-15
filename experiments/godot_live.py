"""Mesure la réception Godot pendant la projection Kafka de lots M13."""

import json
import argparse
import os
import shutil
import subprocess
import sys
import threading
import time
from contextlib import closing
from datetime import datetime
from pathlib import Path
from statistics import median
from urllib.request import ProxyHandler, build_opener

from kafka import KafkaConsumer

from backend.events.contract import DECISIONS, EVENTS, METRICS, utc
from backend.events.kafka_io import create_topics, publish
from backend.events.store import Store
from experiments.analyze import write_csv

BOOTSTRAP = "127.0.0.1:19094"
GODOT = Path(
    "C:/Users/Nero/Desktop/fievre-grise/.tools/godot/Godot_v4.4.1-stable_win64_console.exe"
)


def run(population, root):
    directory = root / str(population)
    directory.mkdir(parents=True)
    source = directory / "source.sqlite3"
    projection = directory / "projection.sqlite3"
    output = directory / "godot.json"
    shutil.copyfile(f"results/m13-load/n{population}/events.sqlite3", source)
    run_info = json.loads(
        Path(f"results/m13-load/n{population}/run/resume.json").read_bytes()
    )
    run_id = run_info["run_id"]
    with Store(source) as store:
        expected = len(store.pending(limit=1000000))
    with Store(projection):
        pass
    errors = []
    ready = threading.Event()

    def consume():
        try:
            with (
                Store(projection) as store,
                closing(
                    KafkaConsumer(
                        EVENTS,
                        DECISIONS,
                        METRICS,
                        bootstrap_servers=BOOTSTRAP,
                        group_id=f"m13-godot-{population}",
                        enable_auto_commit=False,
                        auto_offset_reset="latest",
                        allow_auto_create_topics=False,
                    )
                ) as consumer,
            ):
                while not consumer.assignment():
                    consumer.poll(timeout_ms=250)
                ready.set()
                received = 0
                deadline = time.monotonic() + 300
                while received < expected:
                    if time.monotonic() > deadline:
                        raise TimeoutError("Projection incomplète")
                    batches = consumer.poll(timeout_ms=250, max_records=300)
                    stamp = utc()
                    for batch in batches.values():
                        for record in batch:
                            status = store.ingest(
                                record.topic,
                                record.partition,
                                record.offset,
                                record.value,
                                record.key,
                                stamp,
                            )
                            if status != "applied":
                                raise ValueError(f"Message {status}")
                            received += 1
                    if batches:
                        consumer.commit()
        except Exception as error:
            errors.append(error)
            ready.set()

    thread = threading.Thread(target=consume)
    thread.start()
    api = viewer = None
    viewer_connected = threading.Event()
    viewer_output = []
    try:
        if not ready.wait(30) or errors:
            raise RuntimeError(f"Consommateur indisponible: {errors}")
        api = subprocess.Popen(
            [
                sys.executable,
                "-B",
                "-m",
                "backend.api",
                "--port",
                "18765",
                "--projection",
                str(projection),
                "--memory-db",
                str(directory / "memory.sqlite3"),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        client = build_opener(ProxyHandler({}))
        for _ in range(100):
            try:
                with client.open("http://127.0.0.1:18765/health", timeout=1):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            raise TimeoutError("Passerelle indisponible")
        viewer = subprocess.Popen(
            [
                str(GODOT),
                "--headless",
                "--path",
                "apps/godot",
                "--script",
                "res://VerifyKpiM08.gd",
                "--",
                f"ws://127.0.0.1:18765/kpi/{run_id}",
                str(output),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        def read_viewer():
            for line in viewer.stdout:
                viewer_output.append(line)
                if b"M08_KPI_CONNECTED" in line:
                    viewer_connected.set()

        reader = threading.Thread(target=read_viewer, daemon=True)
        reader.start()
        if not viewer_connected.wait(45):
            raise TimeoutError("Connexion WebSocket Godot non confirmée")
        with Store(source) as store:
            assert publish(store, BOOTSTRAP) == expected
        thread.join(300)
        if thread.is_alive() or errors:
            raise RuntimeError(f"Projection interrompue: {errors}")
        viewer.wait(timeout=60)
        reader.join(timeout=5)
        stderr = viewer.stderr.read()
        if viewer.returncode:
            raise RuntimeError(f"Godot: {viewer_output} {stderr}")
        rows = json.loads(output.read_bytes())
        assert len(rows) == 337
        assert [int(row["payload"]["tick"]) for row in rows] == list(range(337))
        delays = sorted(
            (
                row["godot_received_epoch"]
                - datetime.fromisoformat(row["projected_at"]).timestamp()
            )
            * 1000
            for row in rows
        )
        if delays[0] < -5:
            raise ValueError("Horloges système incohérentes")
        return {
            "population": population,
            "messages": expected,
            "metrics": len(rows),
            "median_ms": median(delays),
            "p95_ms": delays[int(0.95 * (len(delays) - 1))],
            "min_ms": delays[0],
            "max_ms": delays[-1],
        }
    finally:
        for process in (viewer, api):
            if process and process.poll() is None:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                        stdout=subprocess.DEVNULL,
                        check=False,
                    )
                else:
                    process.terminate()
                process.wait(timeout=10)
        thread.join(300)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/m13-godot"))
    parser.add_argument(
        "--populations",
        nargs="+",
        type=int,
        default=(20, 60, 120),
        choices=(20, 60, 120),
    )
    args = parser.parse_args()
    root = args.output.absolute()
    root.mkdir(parents=True)
    create_topics(BOOTSTRAP)
    results = []
    for population in args.populations:
        row = run(population, root)
        results.append(row)
        print(json.dumps(row), flush=True)
    write_csv(root / "godot_timings.csv", results)
