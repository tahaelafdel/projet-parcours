import logging
from contextlib import closing
from time import monotonic, sleep

from kafka import KafkaConsumer, KafkaProducer
from kafka.admin import KafkaAdminClient, NewTopic
from kafka.errors import KafkaError, TopicAlreadyExistsError

from .contract import DECISIONS, EVENTS, METRICS, TOPICS, utc
from .store import Store


def create_topics(bootstrap: str) -> None:
    with closing(
        KafkaAdminClient(bootstrap_servers=bootstrap, bootstrap_timeout_ms=4000)
    ) as admin:
        for topic in TOPICS:
            try:
                admin.create_topics(
                    [
                        NewTopic(
                            topic,
                            num_partitions=1,
                            replication_factor=1,
                            topic_configs={"retention.ms": "604800000"},
                        )
                    ],
                    timeout_ms=8000,
                )
            except TopicAlreadyExistsError:
                pass


def producer(bootstrap: str) -> KafkaProducer:
    return KafkaProducer(
        bootstrap_servers=bootstrap,
        acks="all",
        enable_idempotence=True,
        allow_auto_create_topics=False,
        bootstrap_timeout_ms=3000,
        max_block_ms=4000,
        request_timeout_ms=5000,
        delivery_timeout_ms=9000,
        linger_ms=5,
    )


def publish(store: Store, bootstrap: str, follow: bool = False) -> int:
    total = 0
    while True:
        try:
            client = producer(bootstrap)
            try:
                while True:
                    rows = store.pending()
                    if not rows:
                        if not follow:
                            return total
                        sleep(0.2)
                        continue
                    futures = [
                        client.send(
                            row["topic"],
                            key=row["record_key"].encode(),
                            value=row["body"].encode(),
                        )
                        for row in rows
                    ]
                    for ack in futures:
                        ack.get(timeout=10)
                    store.published([row["id"] for row in rows])
                    total += len(rows)
            finally:
                client.close(timeout=1)
        except KafkaError as error:
            if not follow:
                raise
            logging.warning("Publication différée : %s", error)
            sleep(1)


def consume(
    store: Store, bootstrap: str, group: str, seconds: float | None
) -> dict[str, int]:
    counts = dict.fromkeys(("applied", "duplicate", "invalid"), 0)
    until = monotonic() + seconds if seconds is not None else None
    with closing(
        KafkaConsumer(
            EVENTS,
            DECISIONS,
            METRICS,
            bootstrap_servers=bootstrap,
            group_id=group,
            enable_auto_commit=False,
            auto_offset_reset="earliest",
            allow_auto_create_topics=False,
            bootstrap_timeout_ms=4000,
        )
    ) as consumer:
        while until is None or monotonic() < until:
            batches = consumer.poll(timeout_ms=250, max_records=300)
            received_at = utc()
            for batch in batches.values():
                for record in batch:
                    outcome = store.ingest(
                        record.topic,
                        record.partition,
                        record.offset,
                        record.value,
                        record.key,
                        received_at,
                    )
                    counts[outcome] += 1
            if batches:
                consumer.commit()
    return counts
