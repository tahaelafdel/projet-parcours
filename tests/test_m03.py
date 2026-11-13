import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError

from backend.config import load_run
from backend.events.contract import (
    EVENTS,
    INVALID,
    METRICS,
    INVALID_VALIDATOR,
    VALIDATOR,
    encode,
)
from backend.events.store import RunRecorder, Store
from backend.simulation.baseline import Baseline, Event
from backend.simulation.world import Scenario


ROOT = Path(__file__).resolve().parents[1]


class M03(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(tmp.cleanup)
        self.database = Path(tmp.name) / "events.sqlite3"
        run = replace(load_run(ROOT / "configs/runs/baseline.yaml"), population=20)
        self.sim = Baseline(Scenario(run, ROOT / "configs/scenarios/corvale_map.yaml"))

    def test_transactions_reconstruction_and_versioned_metadata(self):
        for schema in (VALIDATOR.schema, INVALID_VALIDATOR.schema):
            Draft202012Validator.check_schema(schema)
        with Store(self.database) as store:
            recorder = RunRecorder(store, self.sim)
            recorder.save(self.sim, ())
            count = len(store.pending())
            with self.assertRaises(ValidationError):
                recorder.save(
                    self.sim,
                    [
                        Event(0, "metric", None, self.sim.curve_point()),
                        Event(0, "decision", "x", {}),
                    ],
                )
            self.assertEqual(recorder.seq, 1)
            self.assertEqual(len(store.pending()), count)
            for i in range(37):
                recorder.save(self.sim, list(self.sim.step()), complete=i == 36)
            row = store.db.execute("SELECT body FROM decisions LIMIT 1").fetchone()
            decision = json.loads(row[0])
            self.assertEqual(decision["payload"]["provider"], "rules")
            self.assertLessEqual(
                decision["payload"]["observed_through"], decision["simulated_at"]
            )
            self.assertEqual(
                store.db.execute("SELECT COUNT(*) FROM outbox").fetchone()[0],
                recorder.seq,
            )
        with Store(self.database) as reopened:
            recent = reopened.reconstruct(recorder.run_id)
            beginning = reopened.reconstruct(recorder.run_id, from_start=True)
            self.assertEqual(recent["snapshot_tick"], 24)
            self.assertEqual(recent["tick"], 37)
            self.assertEqual(recent["state"], beginning["state"])

    def test_deduplication_and_quarantine_are_durable(self):
        with Store(self.database) as store:
            recorder = RunRecorder(store, self.sim)
            recorder.save(self.sim, ())
            (row,) = store.pending()
            raw = row["body"].encode()
            key = recorder.run_id.encode()
            self.assertEqual(store.ingest(METRICS, 0, 1, raw, key), "applied")
        with Store(self.database) as store:
            self.assertEqual(store.ingest(METRICS, 0, 2, raw, key), "duplicate")
            conflict = json.loads(raw)
            conflict["payload"]["S"] = 42
            self.assertEqual(
                store.ingest(METRICS, 0, 3, encode(conflict).encode(), key), "invalid"
            )
            self.assertEqual(store.ingest(EVENTS, 0, 4, None, key), "invalid")
            self.assertEqual(store.ingest(EVENTS, 0, 4, None, key), "invalid")
            self.assertEqual(
                store.db.execute("SELECT total FROM projection_counts").fetchone()[0], 1
            )
            self.assertEqual(
                store.db.execute("SELECT COUNT(*) FROM quarantine").fetchone()[0], 2
            )
            self.assertEqual(sum(r["topic"] == INVALID for r in store.pending()), 2)
