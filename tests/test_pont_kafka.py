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
        self.stats = {"published": 0, "projected": 0, "invalid": 0, "lag_ms": None}
        self.writer = Store(Path(folder) / "source.sqlite3")


class Bridge(unittest.TestCase):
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
