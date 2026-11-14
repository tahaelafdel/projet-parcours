import base64
import hashlib
import json
import logging
import sqlite3
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

from jsonschema import ValidationError

from ..config import mapping
from .contract import INVALID, INVALID_VALIDATOR, encode, topic, utc, validate

DDL = """
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY, configuration TEXT NOT NULL, seed TEXT NOT NULL,
    versions TEXT NOT NULL, status TEXT NOT NULL, tick INTEGER NOT NULL,
    last_seq INTEGER NOT NULL, state TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    run_id TEXT NOT NULL REFERENCES runs, seq INTEGER NOT NULL,
    event_id TEXT NOT NULL UNIQUE, kind TEXT NOT NULL, body TEXT NOT NULL,
    PRIMARY KEY(run_id, seq)
);
CREATE TABLE IF NOT EXISTS decisions (
    event_id TEXT PRIMARY KEY REFERENCES events(event_id), run_id TEXT NOT NULL, agent_id TEXT NOT NULL,
    seq INTEGER NOT NULL, body TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS decisions_run ON decisions(run_id, seq);
CREATE TABLE IF NOT EXISTS snapshots (
    run_id TEXT NOT NULL REFERENCES runs, tick INTEGER NOT NULL, last_seq INTEGER NOT NULL,
    state TEXT NOT NULL, PRIMARY KEY(run_id, tick)
);
CREATE TABLE IF NOT EXISTS documents (
    run_id TEXT NOT NULL REFERENCES runs, document_id TEXT NOT NULL,
    owner TEXT, available_at INTEGER NOT NULL, source TEXT NOT NULL, body TEXT NOT NULL,
    PRIMARY KEY(run_id, document_id)
);
CREATE INDEX IF NOT EXISTS documents_access ON documents(run_id, owner, available_at);
CREATE TABLE IF NOT EXISTS outbox (
    id INTEGER PRIMARY KEY, event_id TEXT NOT NULL UNIQUE, topic TEXT NOT NULL,
    record_key TEXT NOT NULL, body TEXT NOT NULL, published_at TEXT
);
CREATE INDEX IF NOT EXISTS outbox_pending ON outbox(id) WHERE published_at IS NULL;
CREATE TABLE IF NOT EXISTS inbox (
    event_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, seq INTEGER NOT NULL,
    kind TEXT NOT NULL, body TEXT NOT NULL, UNIQUE(run_id, seq)
);
CREATE TABLE IF NOT EXISTS projection_counts (
    run_id TEXT NOT NULL, kind TEXT NOT NULL, total INTEGER NOT NULL,
    PRIMARY KEY(run_id, kind)
);
CREATE TABLE IF NOT EXISTS metric_timings (
    event_id TEXT PRIMARY KEY REFERENCES inbox(event_id),
    kafka_received_at TEXT NOT NULL,
    projected_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS quarantine (
    event_id TEXT PRIMARY KEY, body TEXT NOT NULL
);
"""


def resident_state(sim) -> dict:
    return {key: asdict(resident) for key, resident in sim.world.residents.items()}


def apply_event(state: dict, event: dict, tick_minutes: int) -> None:
    kind = event["type"]
    if kind not in {"movement", "health", "belief", "decision"}:
        return
    resident = state[event["agent_id"]]
    payload = event["payload"]
    if kind == "movement":
        resident["location"] = payload["destination"]
    elif kind == "health":
        resident.update(
            state=payload["to"],
            since=event["simulated_at"] // (tick_minutes * 60),
            severe=payload["severe"],
        )
    elif kind == "belief":
        resident["beliefs"].update(payload["changes"])
        resident["trust"] = payload["trust"]
    else:
        resident["action"] = payload["action"]
        resident["beliefs"]["intention_precaution"] = (
            "reduire" if payload["action"] == "dispensaire" else payload["action"]
        )


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, timeout=10)
        self.db.row_factory = sqlite3.Row
        try:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA foreign_keys=ON")
            self.db.executescript(DDL)
        except BaseException:
            self.db.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.db.close()

    def enqueue(self, event_id: str, destination: str, key: str, body: str) -> None:
        self.db.execute(
            "INSERT INTO outbox(event_id,topic,record_key,body) VALUES (?,?,?,?)",
            (event_id, destination, key, body),
        )

    def pending(self, limit=200) -> list:
        return self.db.execute(
            "SELECT * FROM outbox WHERE published_at IS NULL ORDER BY id LIMIT ?",
            (limit,),
        ).fetchall()

    def published(self, ids: list[int]) -> None:
        with self.db:
            self.db.executemany(
                "UPDATE outbox SET published_at=? WHERE id=?",
                [(utc(), key) for key in ids],
            )

    def reconstruct(self, run_id: str, from_start: bool = False) -> dict:
        run = self.db.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
        if run is None:
            raise ValueError(f"Run inconnu : {run_id}")
        order = "ASC" if from_start else "DESC"
        snapshot = self.db.execute(
            f"SELECT * FROM snapshots WHERE run_id=? AND last_seq<=? ORDER BY tick {order} LIMIT 1",
            (run_id, run["last_seq"]),
        ).fetchone()
        state = json.loads(snapshot["state"])
        tick_minutes = json.loads(run["configuration"])["scenario"]["clock"][
            "tick_minutes"
        ]
        records = self.db.execute(
            "SELECT seq,body FROM events WHERE run_id=? AND seq>? AND seq<=? ORDER BY seq",
            (run_id, snapshot["last_seq"], run["last_seq"]),
        )
        expected = snapshot["last_seq"]
        for record in records:
            expected += 1
            if record["seq"] != expected:
                raise ValueError("Journal incomplet : rupture de séquence")
            apply_event(state, json.loads(record["body"]), tick_minutes)
        if expected != run["last_seq"] or state != json.loads(run["state"]):
            raise ValueError("L'état reconstruit diffère de l'état courant")
        return {
            "run_id": run_id,
            "tick": run["tick"],
            "last_seq": expected,
            "snapshot_tick": snapshot["tick"],
            "status": run["status"],
            "state": state,
        }

    def ingest(
        self,
        destination: str,
        partition: int,
        offset: int,
        raw: bytes | None,
        key: bytes | None,
        received_at: str | None = None,
    ) -> str:
        if raw is None:
            return self.reject(
                destination, partition, offset, b"", "Message Kafka sans valeur"
            )
        try:
            event = json.loads(raw)
            validate(event)
            body = encode(event)
            if destination != topic(event["type"]) or key != event["run_id"].encode():
                raise ValueError("Topic ou clé Kafka incompatible avec l'événement")
            with self.db:
                result = self.db.execute(
                    "INSERT OR IGNORE INTO inbox VALUES (?,?,?,?,?)",
                    (
                        event["event_id"],
                        event["run_id"],
                        event["seq"],
                        event["type"],
                        body,
                    ),
                )
                if result.rowcount == 0:
                    previous = self.db.execute(
                        "SELECT body FROM inbox WHERE event_id=?", (event["event_id"],)
                    ).fetchone()
                    if previous and previous["body"] == body:
                        return "duplicate"
                    raise ValueError(
                        "Identifiant ou séquence réutilisé avec un contenu différent"
                    )
                self.db.execute(
                    "INSERT INTO projection_counts VALUES (?,?,1) ON CONFLICT(run_id,kind) DO UPDATE SET total=total+1",
                    (event["run_id"], event["type"]),
                )
                if event["type"] == "metric":
                    self.db.execute(
                        "INSERT INTO metric_timings VALUES (?,?,?)",
                        (event["event_id"], received_at or utc(), utc()),
                    )
                return "applied"
        except (UnicodeError, ValueError, ValidationError, RecursionError) as exc:
            reason = exc.message if isinstance(exc, ValidationError) else str(exc)
            return self.reject(destination, partition, offset, raw, reason[:400])

    def reject(
        self, destination: str, partition: int, offset: int, raw: bytes, reason: str
    ) -> str:
        event_id = f"{destination}:{partition}:{offset}"
        record = {
            "schema_version": 1,
            "event_id": event_id,
            "topic": destination,
            "partition": partition,
            "offset": offset,
            "processed_at": utc(),
            "reason": reason,
            "raw_size": len(raw),
            "raw_sha256": hashlib.sha256(raw).hexdigest(),
            "raw_prefix_base64": base64.b64encode(raw[:4096]).decode(),
        }
        INVALID_VALIDATOR.validate(record)
        body = encode(record)
        with self.db:
            inserted = self.db.execute(
                "INSERT OR IGNORE INTO quarantine VALUES (?,?)", (event_id, body)
            ).rowcount
            if inserted:
                self.enqueue(event_id, INVALID, event_id, body)
        if inserted:
            logging.warning("Quarantaine %s : %s", event_id, reason)
        return "invalid"


class RunRecorder:
    def __init__(self, store: Store, sim):
        self.store = store
        self.run_id = str(uuid4())
        self.seq = 0
        self.last_metric = 0
        run = sim.scenario.run
        map_path = sim.scenario.map_path
        configuration = {
            "population": run.population,
            "roles": run.roles,
            "mode": run.mode,
            "epidemic_model": run.epidemic_model,
            "scenario": run.scenario,
            "map": mapping(map_path),
            "models": {"small": run.models.small, "large": run.models.large},
        }
        engine = Path(__file__).resolve().parents[1] / "simulation"
        versions = {
            "schema_version": 1,
            "scenario": run.scenario["version"],
            "simulation_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(engine.glob("*.py"))
            },
        }
        state = encode(resident_state(sim))
        with store.db:
            store.db.execute(
                "INSERT INTO runs VALUES (?,?,?,?,?,?,?,?)",
                (
                    self.run_id,
                    encode(configuration),
                    str(run.seed),
                    encode(versions),
                    "running",
                    0,
                    0,
                    state,
                ),
            )
            store.db.execute(
                "INSERT INTO snapshots VALUES (?,?,?,?)", (self.run_id, 0, 0, state)
            )
            for doc in run.scenario["events"]:
                if doc["audience"] == "ville":
                    store.db.execute(
                        "INSERT INTO documents VALUES (?,?,?,?,?,?)",
                        (
                            self.run_id,
                            doc["id"],
                            None,
                            (doc["day"] - 1) * 86400 + doc["hour"] * 3600,
                            "scenario:" + run.scenario["id"],
                            encode(doc),
                        ),
                    )

    def save(self, sim, events, complete: bool = False) -> None:
        seq = self.seq
        last_metric = self.last_metric
        sources = {}
        tick_seconds = sim.clock.tick_minutes * 60
        with self.store.db:
            for kind, tick, agent, payload in [
                *((e.kind, e.tick, e.agent_id, dict(e.payload)) for e in events),
                ("metric", sim.clock.tick, None, sim.curve_point()),
            ]:
                seq += 1
                now = tick * tick_seconds
                event = {
                    "schema_version": 1,
                    "event_id": f"{self.run_id}:{seq}",
                    "run_id": self.run_id,
                    "type": kind,
                    "seq": seq,
                    "simulated_at": now,
                    "processed_at": utc(),
                    "payload": payload,
                }
                if agent is not None:
                    event["agent_id"] = agent
                if kind == "decision":
                    payload.update(
                        observed_through=now,
                        world_version=last_metric,
                        provider="rules",
                        model=None,
                        memory_ids=[],
                        inference={
                            "calls": 0,
                            "input_tokens": 0,
                            "output_tokens": 0,
                            "latency_ms": 0,
                            "status": "not_applicable",
                        },
                    )
                if kind in ("message", "belief", "exposure", "health"):
                    source_key = (
                        agent,
                        payload.get("source")
                        if kind in ("message", "belief")
                        else "exposure",
                    )
                    if kind in ("message", "exposure"):
                        sources[source_key] = event["event_id"]
                    elif source_key in sources:
                        event["causation_id"] = sources[source_key]
                validate(event)
                body = encode(event)
                self.store.db.execute(
                    "INSERT INTO events VALUES (?,?,?,?,?)",
                    (self.run_id, seq, event["event_id"], kind, body),
                )
                if kind == "decision":
                    self.store.db.execute(
                        "INSERT INTO decisions VALUES (?,?,?,?,?)",
                        (event["event_id"], self.run_id, agent, seq, body),
                    )
                if kind == "message":
                    self.store.db.execute(
                        "INSERT INTO documents VALUES (?,?,?,?,?,?)",
                        (
                            self.run_id,
                            event["event_id"],
                            agent,
                            now,
                            payload["source"],
                            encode(payload),
                        ),
                    )
                if kind == "metric":
                    last_metric = seq
                self.store.enqueue(event["event_id"], topic(kind), self.run_id, body)
            tick = sim.clock.tick
            state = encode(resident_state(sim))
            self.store.db.execute(
                "UPDATE runs SET tick=?,last_seq=?,state=?,status=? WHERE run_id=?",
                (tick, seq, state, "completed" if complete else "running", self.run_id),
            )
            if tick % (1440 // sim.clock.tick_minutes) == 0:
                self.store.db.execute(
                    "INSERT OR REPLACE INTO snapshots VALUES (?,?,?,?)",
                    (self.run_id, tick, seq, state),
                )
        self.seq = seq
        self.last_metric = last_metric
