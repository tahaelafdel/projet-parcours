"""Qualification Kafka réelle sur un projet Compose isolé."""

import argparse
import json
import os
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from kafka import KafkaConsumer, TopicPartition
from kafka.errors import KafkaError

from backend.events.contract import EVENTS, INVALID, TOPICS
from backend.events.kafka_io import consume, create_topics, producer, publish
from backend.events.store import Store


def crash_after_ack(database, bootstrap):
    with Store(database) as store:
        rows = store.pending(50)
        client = producer(bootstrap)
        futures = [
            client.send(
                r["topic"], key=r["record_key"].encode(), value=r["body"].encode()
            )
            for r in rows
        ]
        for future in futures:
            future.get(timeout=10)
        os._exit(73)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--port", type=int, default=19093)
    parser.add_argument("--crash", action="store_true")
    args = parser.parse_args()
    directory = args.directory.absolute()
    bootstrap = f"127.0.0.1:{args.port}"
    database = directory / "source.sqlite3"
    if args.crash:
        crash_after_ack(database, bootstrap)
    directory.mkdir(parents=True)
    namespace = "fievre-m03-" + uuid4().hex[:10]
    env = dict(os.environ, KAFKA_PORT=str(args.port))

    def docker(*command):
        subprocess.run(
            ["docker", "compose", "-p", namespace, *command],
            env=env,
            check=True,
            timeout=100,
        )

    try:
        docker("up", "-d", "--wait", "--wait-timeout", "60", "kafka")
        create_topics(bootstrap)
        create_topics(bootstrap)
        docker("stop", "kafka")
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "backend",
                "baseline",
                "--population",
                "20",
                "--database",
                str(database),
                "--output",
                str(directory / "run"),
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        run = json.loads(result.stdout)
        with Store(database) as store:
            pending = store.db.execute(
                "SELECT COUNT(*) FROM outbox WHERE published_at IS NULL"
            ).fetchone()[0]
            assert pending == run["events"] + 337
            try:
                publish(store, bootstrap)
            except KafkaError:
                pass
            else:
                raise AssertionError("Le broker arrêté ne devrait pas acquitter le lot")
            assert (
                store.db.execute(
                    "SELECT COUNT(*) FROM outbox WHERE published_at IS NULL"
                ).fetchone()[0]
                == pending
            )

        docker("up", "-d", "--wait", "--wait-timeout", "60", "kafka")
        child = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "tests.kafka_m03",
                str(directory),
                "--port",
                str(args.port),
                "--crash",
            ],
            timeout=25,
        )
        assert child.returncode == 73, child.returncode
        with Store(database) as store:
            assert (
                store.db.execute(
                    "SELECT COUNT(*) FROM outbox WHERE published_at IS NULL"
                ).fetchone()[0]
                == pending
            )
            assert publish(store, bootstrap) == pending
            assert not store.pending()
            rebuilt = store.reconstruct(run["run_id"], from_start=True)
            assert rebuilt["tick"] == 336 and rebuilt["last_seq"] == pending

        client = producer(bootstrap)
        try:
            client.send(EVENTS, key=b"m03-probe", value=b'{"schema_version":999}').get(
                timeout=10
            )
        finally:
            client.close(timeout=1)

        group = "m03-qualification"
        destination = directory / "projection.sqlite3"
        with Store(destination) as sink:
            counts = consume(sink, bootstrap, group, 40)
            assert counts == {"applied": pending, "duplicate": 50, "invalid": 1}, counts
            assert (
                sink.db.execute("SELECT SUM(total) FROM projection_counts").fetchone()[
                    0
                ]
                == pending
            )
            assert publish(sink, bootstrap) == 1
            (invalid_id,) = sink.db.execute(
                "SELECT event_id FROM quarantine"
            ).fetchone()
        with Store(destination) as sink:
            resumed = consume(sink, bootstrap, group, 4)
            assert not any(resumed.values()), resumed

        with closing(
            KafkaConsumer(
                bootstrap_servers=bootstrap, group_id=None, bootstrap_timeout_ms=4000
            )
        ) as client:
            assert set(TOPICS) <= client.topics()
            part = TopicPartition(INVALID, 0)
            client.assign([part])
            client.seek_to_beginning(part)
            records = client.poll(timeout_ms=5000, max_records=10).get(part, [])
            assert len(records) == 1 and records[0].key.decode() == invalid_id
            quarantine = json.loads(records[0].value)
            assert quarantine["reason"] and quarantine["offset"] >= 0

        evidence = {
            "broker": "apache/kafka:4.4.0",
            "run": run,
            "pending_with_broker_stopped": pending,
            "producer_exit_after_ack": child.returncode,
            "consumed": counts,
            "after_consumer_restart": resumed,
            "reconstructed": {k: v for k, v in rebuilt.items() if k != "state"},
            "quarantine": quarantine,
        }
        (directory / "verification.json").write_text(
            json.dumps(evidence, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps(evidence))
    finally:
        # Le volume appartient au projet de qualification créé pour cet essai.
        docker("down", "-v")


if __name__ == "__main__":
    main()
