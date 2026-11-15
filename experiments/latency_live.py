"""Mesure événement vers indicateur projeté pendant une simulation active."""

import json
import argparse
import subprocess
import sys
import threading
import time
from contextlib import closing
from pathlib import Path

from kafka import KafkaConsumer

from backend.events.contract import DECISIONS, EVENTS, METRICS, utc
from backend.events.kafka_io import create_topics, producer
from backend.events.store import Store

BOOTSTRAP = "127.0.0.1:19095"


def run(population, root):
    folder = root / str(population)
    folder.mkdir(parents=True)
    source = folder / "source.sqlite3"
    projection = folder / "projection.sqlite3"
    with Store(source), Store(projection):
        pass
    ready = threading.Event()
    done = threading.Event()
    counts = []
    errors = []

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
                        group_id=f"m13-live-{population}",
                        enable_auto_commit=False,
                        auto_offset_reset="latest",
                        allow_auto_create_topics=False,
                    )
                ) as consumer,
            ):
                while not consumer.assignment():
                    consumer.poll(timeout_ms=250)
                consumer.seek_to_end()
                for partition in consumer.assignment():
                    consumer.position(partition)
                ready.set()
                received = 0
                deadline = time.monotonic() + 600
                while not done.is_set() or received < counts[0]:
                    if time.monotonic() > deadline:
                        raise TimeoutError("Consommation incomplète")
                    batches = consumer.poll(timeout_ms=250, max_records=300)
                    received_at = utc()
                    for batch in batches.values():
                        for record in batch:
                            status = store.ingest(
                                record.topic,
                                record.partition,
                                record.offset,
                                record.value,
                                record.key,
                                received_at,
                            )
                            if status != "applied":
                                raise ValueError(f"Message {status}")
                            received += 1
                    if batches:
                        consumer.commit()
        except Exception as error:
            errors.append(error)
            ready.set()

    consumer = threading.Thread(target=consume)
    consumer.start()
    process = None
    try:
        if not ready.wait(30) or errors:
            raise RuntimeError(f"Consommateur indisponible : {errors}")
        process = subprocess.Popen(
            [
                sys.executable,
                "-B",
                "-m",
                "backend",
                "baseline",
                "--population",
                str(population),
                "--database",
                str(source),
                "--output",
                str(folder / "run"),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        sent = 0
        start = time.perf_counter()
        with Store(source) as store, closing(producer(BOOTSTRAP)) as client:
            while process.poll() is None or store.pending():
                if errors:
                    raise RuntimeError(f"Erreur consommateur : {errors}")
                pending = store.pending()
                if not pending:
                    time.sleep(0.05)
                    continue
                futures = [
                    client.send(
                        row["topic"],
                        key=row["record_key"].encode(),
                        value=row["body"].encode(),
                    )
                    for row in pending
                ]
                for future in futures:
                    future.get(timeout=10)
                store.published([row["id"] for row in pending])
                sent += len(pending)
        stdout, stderr = process.communicate()
        if process.returncode:
            raise RuntimeError(stderr.decode(errors="replace"))
        summary = json.loads(stdout)
        if sent != summary["events"] + 337:
            raise ValueError("Nombre de publications incohérent")
        counts.append(sent)
        done.set()
        consumer.join(600)
        if consumer.is_alive() or errors:
            raise RuntimeError(f"Projection incomplète : {errors}")
        result = {
            "population": population,
            "run_id": summary["run_id"],
            "messages": sent,
            "duration_s": time.perf_counter() - start,
            "ticks": summary["ticks"],
        }
        (folder / "measurement.json").write_text(
            json.dumps(result, indent=2), encoding="utf-8"
        )
        print(json.dumps(result), flush=True)
    finally:
        if process and process.poll() is None:
            process.terminate()
            process.wait(timeout=10)
        if not done.is_set():
            counts.append(0)
            done.set()
        consumer.join(30)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/m13-latency-live"))
    parser.add_argument(
        "--populations",
        type=int,
        nargs="+",
        choices=(20, 60, 120),
        default=(20, 60, 120),
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    create_topics(BOOTSTRAP)
    for population in args.populations:
        run(population, args.output)
