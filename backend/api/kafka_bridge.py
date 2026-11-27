"""Pont Kafka de la passerelle : la partie en direct publie ses événements,
un consommateur les projette, et les indicateurs affichés viennent de là.

simulation → outbox SQLite → Kafka → consommateur → projection SQLite → /kpi → Godot
"""

import json
import logging
import threading
import time
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from kafka import KafkaConsumer
from kafka.errors import KafkaError

from ..events.contract import DECISIONS, EVENTS, METRICS, encode, topic, utc, validate
from ..events.kafka_io import create_topics, producer
from ..events.store import Store

ALLOWED = {
    "movement": ("route", "destination"),
    "contact": ("with", "location", "duration_minutes", "intensity"),
    "exposure": ("model", "infectious_contacts"),
    "health": ("from", "to", "severe"),
    "message": ("source", "claim", "aid", "sender", "sent_tick", "trust", "text"),
    "belief": ("source", "changes", "trust", "cause_accurate", "origin"),
    "test": ("result", "location"),
    "masque": ("location", "stock_restant", "source"),
}
METRIC_KEYS = (
    "tick",
    "S",
    "E",
    "I",
    "R",
    "consensus",
    "accuracy",
    "precautions",
    "district_gap",
    "contacts_per_day",
    "emergence",
    "emergence_day",
    "contacts",
)


class KafkaBridge:
    def __init__(
        self,
        bootstrap: str,
        folder: Path,
        tick_seconds: int = 3600,
        schema_version: int = 2,
    ):
        self.bootstrap = bootstrap
        # 3 pour le scénario étendu (actions et événements supplémentaires).
        self.schema_version = schema_version
        self.run_id = str(uuid4())
        self.tick_seconds = tick_seconds
        self.source = folder / "source.sqlite3"
        self.projection = folder / "projection.sqlite3"
        self.seq = 0
        self.last_tick = -1
        self.verified = 0
        # Délai avant de considérer un événement publié comme perdu.
        self.grace = 30.0
        self.stop = threading.Event()
        self.ready = threading.Event()
        self.errors = []
        self.stats = {
            "published": 0,
            "projected": 0,
            "invalid": 0,
            "lag_ms": None,
            "broker": "ok",
            "outages": 0,
            "resent": 0,
        }
        create_topics(bootstrap)
        with Store(self.projection):
            pass
        self.writer = Store(self.source)
        self.threads = [
            threading.Thread(target=self._consume, daemon=True),
            threading.Thread(target=self._publish, daemon=True),
        ]
        self.threads[0].start()
        if not self.ready.wait(30) or self.errors:
            self.close()
            raise RuntimeError(f"Consommateur Kafka indisponible : {self.errors}")
        self.threads[1].start()

    # --- Écriture par la simulation -----------------------------------------

    def save(self, events, tick, point, labels=None):
        """Enregistre les événements d'un pas et l'indicateur du pas dans l'outbox."""
        labels = labels or {}
        self.last_tick = tick
        now = tick * self.tick_seconds
        rows = [(e.kind, e.tick, e.agent_id, dict(e.payload)) for e in events]
        rows.append(
            ("metric", tick, None, {k: point[k] for k in METRIC_KEYS if k in point})
        )
        with self.writer.db:
            for kind, event_tick, agent, payload in rows:
                self.seq += 1
                if kind == "decision":
                    label = labels.get(agent, "rules")
                    payload = {
                        "action": payload["action"],
                        "observed_through": event_tick * self.tick_seconds,
                        "world_version": event_tick,
                        "provider": label,
                        "model": None if label == "rules" else label,
                        "memory_ids": [],
                        "inference": {
                            "calls": int(payload.get("decided_by") == "model"),
                            "input_tokens": 0,
                            "output_tokens": 0,
                            "latency_ms": 0,
                            "status": "accepted"
                            if payload.get("decided_by") == "model"
                            else "not_applicable",
                        },
                        "decided_by": payload.get("decided_by", "rules"),
                    }
                elif kind in ALLOWED:
                    payload = {k: payload[k] for k in ALLOWED[kind] if k in payload}
                event = {
                    "schema_version": getattr(self, "schema_version", 2),
                    "event_id": f"{self.run_id}:{self.seq}",
                    "run_id": self.run_id,
                    "type": kind,
                    "seq": self.seq,
                    "simulated_at": event_tick * self.tick_seconds
                    if kind != "metric"
                    else now,
                    "processed_at": utc(),
                    "payload": payload,
                }
                if agent is not None:
                    event["agent_id"] = agent
                validate(event)
                self.writer.enqueue(
                    event["event_id"], topic(kind), self.run_id, encode(event)
                )

    def snapshot(self):
        return {"run_id": self.run_id, "enqueued": self.seq} | self.stats

    # --- Fils d'exécution ----------------------------------------------------

    def _publish(self):
        while not self.stop.is_set():
            try:
                with (
                    Store(self.source) as store,
                    closing(producer(self.bootstrap)) as client,
                ):
                    store.db.execute(
                        "ATTACH DATABASE ? AS prj", (str(self.projection),)
                    )
                    checked = time.monotonic()
                    while not self.stop.is_set():
                        if time.monotonic() - checked > 3:
                            checked = time.monotonic()
                            self._reconcile(store)
                        rows = store.pending(400)
                        if not rows:
                            time.sleep(0.02)
                            continue
                        futures = [
                            client.send(
                                row["topic"],
                                key=row["record_key"].encode(),
                                value=row["body"].encode(),
                            )
                            for row in rows
                        ]
                        for future in futures:
                            future.get(timeout=10)
                        store.published([row["id"] for row in rows])
                        self.stats["published"] += len(rows)
                        self.stats["broker"] = "ok"
            except (KafkaError, OSError) as error:
                # Rien n'est marqué publié : l'outbox sera renvoyée à la reprise,
                # et les doublons éventuels sont ignorés à la projection.
                self.stats["broker"] = "reprise"
                logging.warning("Publication Kafka différée : %s", error)
                time.sleep(1)

    def _reconcile(self, store):
        """Renvoie les événements publiés depuis plus de `grace` s et jamais projetés.

        Un broker unique arrêté brutalement peut perdre des messages déjà
        acquittés. L'outbox reste la référence : ce qui manque à la projection
        est remis en file, et la projection ignore les doublons."""
        if self.stats["broker"] != "ok":
            return
        cutoff = (
            datetime.fromtimestamp(time.time() - self.grace, UTC)
            .isoformat()
            .replace("+00:00", "Z")
        )
        rows = store.db.execute(
            """SELECT o.id,
                      EXISTS(SELECT 1 FROM prj.inbox i WHERE i.event_id = o.event_id)
               FROM outbox o
               WHERE o.id > ? AND o.published_at IS NOT NULL AND o.published_at < ?
               ORDER BY o.id LIMIT 5000""",
            (self.verified, cutoff),
        ).fetchall()
        lost = [row[0] for row in rows if not row[1]]
        if lost:
            with store.db:
                store.db.executemany(
                    "UPDATE outbox SET published_at = NULL WHERE id = ?",
                    [(key,) for key in lost],
                )
            self.stats["published"] -= len(lost)
            self.stats["resent"] = self.stats.get("resent", 0) + len(lost)
            logging.warning("Réconciliation Kafka : %d événements renvoyés", len(lost))
        for key, seen in rows:
            if not seen:
                break
            self.verified = key

    def _consume(self):
        """Projette les événements de ce run. Après une coupure du broker, le
        consommateur est recréé et reprend à son dernier offset validé."""
        while not self.stop.is_set():
            try:
                with (
                    Store(self.projection) as store,
                    closing(
                        KafkaConsumer(
                            EVENTS,
                            DECISIONS,
                            METRICS,
                            bootstrap_servers=self.bootstrap,
                            group_id=f"jeu-{self.run_id}",
                            enable_auto_commit=False,
                            # Au premier démarrage on se place à la fin (seek_to_end).
                            # Si le broker a perdu la fin d'un journal, on relit
                            # depuis le début : la projection ignore les doublons.
                            auto_offset_reset="earliest",
                            allow_auto_create_topics=False,
                            bootstrap_timeout_ms=4000,
                            reconnect_backoff_ms=200,
                            reconnect_backoff_max_ms=2000,
                            session_timeout_ms=10000,
                            heartbeat_interval_ms=3000,
                        )
                    ) as consumer,
                ):
                    while not consumer.assignment():
                        consumer.poll(timeout_ms=250)
                        if self.stop.is_set():
                            return
                    if not self.ready.is_set():
                        # Premier démarrage : ne lire que ce run, à partir de maintenant.
                        consumer.seek_to_end()
                        for partition in consumer.assignment():
                            consumer.position(partition)
                        self.ready.set()
                    self.stats["broker"] = "ok"
                    while not self.stop.is_set():
                        batches = consumer.poll(timeout_ms=100, max_records=500)
                        received_at = utc()
                        for batch in batches.values():
                            for record in batch:
                                if record.key != self.run_id.encode():
                                    continue
                                status = store.ingest(
                                    record.topic,
                                    record.partition,
                                    record.offset,
                                    record.value,
                                    record.key,
                                    received_at,
                                )
                                if status == "applied":
                                    self.stats["projected"] += 1
                                    if record.topic == METRICS:
                                        self._lag(record.value)
                                elif status == "invalid":
                                    self.stats["invalid"] += 1
                        if batches:
                            consumer.commit()
            except Exception as error:  # noqa: BLE001 - coupure du broker : on reprend
                if not self.ready.is_set():
                    self.errors.append(error)
                    self.ready.set()
                    return
                self.stats["broker"] = "reprise"
                self.stats["outages"] = self.stats.get("outages", 0) + 1
                logging.warning("Consommation Kafka interrompue, reprise : %s", error)
                time.sleep(2)

    def _lag(self, raw):
        processed = json.loads(raw)["processed_at"].replace("Z", "+00:00")
        delta = datetime.now(
            datetime.fromisoformat(processed).tzinfo
        ) - datetime.fromisoformat(processed)
        self.stats["lag_ms"] = round(delta.total_seconds() * 1000)

    def close(self):
        self.stop.set()
        for thread in self.threads:
            if thread.is_alive():
                thread.join(5)
        self.writer.db.close()
