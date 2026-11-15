"""Mesure publication et projection Kafka sur les runs M13 existants."""

import json
import shutil
import time
from contextlib import closing
from pathlib import Path

from kafka import KafkaConsumer

from backend.events.contract import DECISIONS, EVENTS, METRICS, utc
from backend.events.kafka_io import create_topics, publish
from backend.events.store import Store
from experiments.analyze import write_csv


def main():
    root = Path("results/m13-kafka")
    root.mkdir(parents=True)
    bootstrap = "127.0.0.1:19093"
    create_topics(bootstrap)
    results = []
    with closing(
        KafkaConsumer(
            EVENTS,
            DECISIONS,
            METRICS,
            bootstrap_servers=bootstrap,
            group_id="m13-load",
            enable_auto_commit=False,
            auto_offset_reset="earliest",
            allow_auto_create_topics=False,
        )
    ) as consumer:
        for population in (20, 60, 120):
            source = root / f"source-{population}.sqlite3"
            projection = root / f"projection-{population}.sqlite3"
            shutil.copyfile(f"results/m13-load/n{population}/events.sqlite3", source)
            with Store(source) as store:
                expected = len(store.pending(limit=1000000))
                started = time.perf_counter()
                published = publish(store, bootstrap)
                publish_seconds = time.perf_counter() - started
                assert published == expected and not store.pending()
            counts = dict.fromkeys(("applied", "duplicate", "invalid"), 0)
            started = time.perf_counter()
            with Store(projection) as store:
                while sum(counts.values()) < expected:
                    if time.perf_counter() - started > 180:
                        raise TimeoutError("Projection incomplète")
                    batches = consumer.poll(timeout_ms=250, max_records=300)
                    received = utc()
                    for batch in batches.values():
                        for record in batch:
                            status = store.ingest(
                                record.topic,
                                record.partition,
                                record.offset,
                                record.value,
                                record.key,
                                received,
                            )
                            counts[status] += 1
                    if batches:
                        consumer.commit()
            consume_seconds = time.perf_counter() - started
            assert counts == {"applied": expected, "duplicate": 0, "invalid": 0}
            row = {
                "population": population,
                "messages": expected,
                "publish_seconds": publish_seconds,
                "publish_per_second": expected / publish_seconds,
                "projection_seconds": consume_seconds,
                "projection_per_second": expected / consume_seconds,
            }
            results.append(row)
            print(json.dumps(row), flush=True)
    write_csv(root / "kafka.csv", results)


if __name__ == "__main__":
    main()
