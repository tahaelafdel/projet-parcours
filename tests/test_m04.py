import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.api.app import make_app


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/runs/baseline.yaml"


class M04(unittest.TestCase):
    def test_command_delta_reconnection_and_replay(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            recording = Path(tmp) / "corvale.jsonl"
            with TestClient(make_app(CONFIG, record=recording)) as client:
                with client.websocket_connect("/stream") as socket:
                    first = socket.receive_json()
                    self.assertEqual((first["type"], first["tick"]), ("snapshot", 0))
                    self.assertTrue(
                        all(
                            a["location"] in first["map"]["locations"]
                            for a in first["agents"].values()
                        )
                    )
                    self.assertEqual(
                        client.post(
                            "/commands", json={"action": "health", "value": 1}
                        ).status_code,
                        409,
                    )
                    self.assertEqual(
                        client.post(
                            "/commands", json={"action": "bulletin", "state": "R"}
                        ).status_code,
                        422,
                    )
                    for action in ("bulletin", "fermer_marche", "pause"):
                        self.assertEqual(
                            client.post(
                                "/commands", json={"action": action}
                            ).status_code,
                            200,
                        )
                    revision = first["revision"]
                    while True:
                        delta = socket.receive_json()
                        self.assertEqual(delta["base_revision"], revision)
                        revision = delta["revision"]
                        if delta["tick"] > 0:
                            break
                    self.assertTrue(delta["market_closed"])
                    self.assertGreater(
                        delta["curve"][-1]["consensus"], first["curve"][-1]["consensus"]
                    )
                    self.assertTrue(
                        {"message", "belief"} <= {p["kind"] for p in delta["pulses"]}
                    )
                with client.websocket_connect("/stream") as socket:
                    fresh = socket.receive_json()
                    self.assertEqual(fresh["type"], "snapshot")
                    self.assertEqual(fresh["session"], first["session"])
                    self.assertGreaterEqual(fresh["revision"], revision)
                    self.assertEqual(len(fresh["curve"]), fresh["tick"] + 1)
                    self.assertTrue(
                        any(a["memories"] for a in fresh["agents"].values())
                    )
                    for agent in fresh["agents"].values():
                        for memory in agent["memories"]:
                            self.assertTrue(
                                memory["source"] and memory["source_event_id"]
                            )
                            self.assertLessEqual(memory["tick"], fresh["tick"])
                    client.post(
                        "/commands", json={"action": "pause"}
                    ).raise_for_status()

            saved = [
                json.loads(line)
                for line in recording.read_text(encoding="utf-8").splitlines()
            ]
            with TestClient(make_app(CONFIG, replay=recording)) as client:
                self.assertEqual(
                    client.post("/commands", json={"action": "rumeur"}).status_code, 409
                )
                with client.websocket_connect("/stream") as socket:
                    replay = socket.receive_json()
                    self.assertEqual(replay["type"], "snapshot")
                    self.assertEqual(replay["mode"], "replay")
                    self.assertEqual(replay["agents"], saved[0]["agents"])
                    client.post(
                        "/commands", json={"action": "pause"}
                    ).raise_for_status()
                    while replay["tick"] == 0:
                        replay = socket.receive_json()
                    expected = next(
                        frame for frame in saved if frame["tick"] == replay["tick"]
                    )
                    self.assertEqual(replay["type"], "delta")
                    self.assertEqual(replay["curve"][-1], expected["curve"][-1])
