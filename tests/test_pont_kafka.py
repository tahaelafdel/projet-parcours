import json
import tempfile
import unittest
from pathlib import Path

from jsonschema import ValidationError

from backend.api.kafka_bridge import KafkaBridge
from backend.api.session import Live
from backend.config import load_run
from backend.events.contract import validate
from backend.events.store import Store
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario


class OfflineBridge(KafkaBridge):
    """Pont sans broker : seule l'écriture dans l'outbox est exercée."""

    def __init__(self, folder):
        self.run_id = "run-test"
        self.tick_seconds = 3600
        self.seq = 0
        self.last_tick = -1
        self.stats = {
            "published": 0,
            "projected": 0,
            "invalid": 0,
            "lag_ms": None,
            "broker": "ok",
            "outages": 0,
            "resent": 0,
        }
        self.writer = Store(Path(folder) / "source.sqlite3")
        self.projection = Path(folder) / "projection.sqlite3"
        self.verified = 0
        self.grace = 0.0
        with Store(self.projection):
            pass


class Bridge(unittest.TestCase):
    def test_events_lost_by_the_broker_are_resent(self):
        with tempfile.TemporaryDirectory() as folder:
            bridge = OfflineBridge(folder)
            try:
                for i in range(3):
                    bridge.writer.enqueue(f"e{i}", "fievre.events", "k", "{}")
                ids = [row["id"] for row in bridge.writer.pending()]
                bridge.writer.published(ids)
                with Store(bridge.projection) as projection, projection.db:
                    projection.db.execute(
                        "INSERT INTO inbox VALUES ('e0','run-test',1,'contact','{}')"
                    )
                bridge.writer.db.execute(
                    "ATTACH DATABASE ? AS prj", (str(bridge.projection),)
                )
                import time

                time.sleep(0.01)
                bridge._reconcile(bridge.writer)
                pending = [row["event_id"] for row in bridge.writer.pending()]
                self.assertEqual(pending, ["e1", "e2"])
                self.assertEqual(bridge.stats["resent"], 2)
                self.assertEqual(bridge.verified, ids[0])
            finally:
                bridge.writer.db.close()

    def test_live_game_events_are_valid_v2_and_queued_for_kafka(self):
        sim = Baseline(
            Scenario(
                load_run(Path("configs/runs/divisee.yaml")),
                Path("configs/scenarios/corvale_map.yaml"),
            )
        )
        with tempfile.TemporaryDirectory() as folder:
            live = Live(sim, None, Path(folder) / "m.sqlite3")
            bridge = OfflineBridge(folder)
            live.bridge = bridge
            try:
                for _ in range(40):
                    live.update(advance=True)
                rows = bridge.writer.pending(100000)
                events = [json.loads(row["body"]) for row in rows]
                self.assertEqual(live.frame["kafka"]["enqueued"], len(events))
                kinds = {event["type"] for event in events}
                self.assertTrue({"contact", "message", "decision", "metric"} <= kinds)
                self.assertTrue(all(event["schema_version"] == 2 for event in events))
                metric = [e for e in events if e["type"] == "metric"][-1]
                self.assertIn("consensus", metric["payload"])
                self.assertEqual(metric["payload"]["tick"], 40)
                texts = [
                    e["payload"]["text"]
                    for e in events
                    if e["type"] == "message" and "text" in e["payload"]
                ]
                self.assertTrue(texts)
            finally:
                bridge.writer.db.close()
                live.repo.close()

    def test_v1_rejects_fields_that_only_v2_allows(self):
        event = {
            "schema_version": 2,
            "event_id": "r:1",
            "run_id": "r",
            "type": "message",
            "seq": 1,
            "simulated_at": 0,
            "processed_at": "2026-11-16T00:00:00Z",
            "agent_id": "a",
            "payload": {"source": "s", "claim": None, "aid": None, "text": "Bonjour"},
        }
        validate(event)
        with self.assertRaises(ValidationError):
            validate(event | {"schema_version": 1})


if __name__ == "__main__":
    unittest.main()
