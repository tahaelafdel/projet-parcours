import io
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from backend.agents.benchmark_m07 import StructuredBenchmark
from backend.agents.decisions import Action, Context
from backend.agents.providers.llamacpp import Generation
from backend.agents.scheduler import Request, Scheduler
from backend.api.session import Live, Replay, packet
from backend.config import load_run
from backend.replay import Journal, read_journal
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario


class InferenceEvidenceM10(unittest.IsolatedAsyncioTestCase):
    async def test_failed_generation_leaves_prompt_and_available_raw_text(self):
        context = Context(
            "agent", 1, 1, 1, "parent", "domicile", True, True, "maintenir"
        )
        scheduler = Scheduler("sync")
        for status, result in (
            ("invalid", Generation("pas du JSON", 20, 3, 1)),
            ("invalid", Generation('{"action":"OPEN_SHOP"}', 20, 3, 1)),
            ("invalid", ConnectionRefusedError("Modèle absent")),
            ("timeout", TimeoutError()),
        ):
            model = StructuredBenchmark("gemma3:test", 18891)
            model.provider.generate = AsyncMock(
                return_value=result,
                side_effect=result if isinstance(result, Exception) else None,
            )
            request = Request(context, model, (Action.STAY_HOME,), 1)
            self.assertEqual(await scheduler.collect([request], lambda _: context), {})
            row = scheduler.journal[-1]
            self.assertEqual(row["status"], status)
            self.assertIsNone(row["effective_at"])
            self.assertIn(context.agent, row["evidence"]["prompt"])
            self.assertEqual(
                row["evidence"].get("text"),
                result.text if isinstance(result, Generation) else None,
            )
        self.assertEqual(scheduler.counters["discarded"], 4)


class ReplayM10(unittest.TestCase):
    def test_killed_backend_leaves_an_unsealed_journal(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            journal = Path(tmp) / "interrupted.jsonl"
            db = Path(tmp) / "memory.sqlite3"
            code = """
import sys
import time
from pathlib import Path
from fastapi.testclient import TestClient
from backend.api.app import make_app

app = make_app(Path("configs/runs/baseline.yaml"),
               memory_db=Path(sys.argv[2]), journal_path=Path(sys.argv[1]))
with TestClient(app) as client:
    response = client.post("/commands", json={"action": "pause"})
    response.raise_for_status()
    deadline = time.monotonic() + 10
    while client.get("/health").json()["tick"] == 0:
        if time.monotonic() >= deadline:
            raise RuntimeError("Horloge live bloquée")
        time.sleep(0.1)
    Path(sys.argv[3]).touch()
    time.sleep(120)
"""
            ready = Path(tmp) / "ready"
            with subprocess.Popen(
                [sys.executable, "-B", "-c", code, str(journal), str(db), str(ready)]
            ) as child:
                try:
                    deadline = time.monotonic() + 45
                    while not ready.exists() and child.poll() is None:
                        self.assertLess(time.monotonic(), deadline)
                        time.sleep(0.1)
                    self.assertTrue(ready.exists())
                finally:
                    if child.poll() is None:
                        if sys.platform == "win32":
                            subprocess.run(
                                ["taskkill", "/PID", str(child.pid), "/T", "/F"],
                                check=True,
                                stdout=subprocess.DEVNULL,
                            )
                        else:
                            child.kill()
            with self.assertRaisesRegex(ValueError, "interrompu avant le sceau final"):
                Replay(journal)

    def test_original_frames_match_and_damage_fails(self):
        root = Path.cwd()
        run = load_run(root / "configs/runs/baseline.yaml")
        sim = Baseline(Scenario(run, root / "configs/scenarios/corvale_map.yaml"))
        stream = io.StringIO()
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            live = Live(
                sim,
                None,
                Path(tmp) / "memory.sqlite3",
                Journal(stream, {"seed": run.seed}),
            )
            try:
                originals = [live.frame]
                live.end = 9
                for _ in range(9):
                    live.update(advance=True)
                    originals.append(live.frame)
            finally:
                live.repo.close()
        rows = [json.loads(line) for line in stream.getvalue().splitlines()]
        with patch(
            "socket.socket", side_effect=AssertionError("Réseau interdit au rejeu")
        ):
            self.assertEqual(read_journal(iter(rows)), originals)
        self.assertEqual(rows[1]["packet"], packet(originals[0]))
        with self.assertRaisesRegex(ValueError, "interrompu"):
            read_journal(iter(rows[:-1]))
        broken = json.loads(stream.getvalue().splitlines()[2])
        broken["packet"]["curve"][-1]["I"] = 999
        with self.assertRaisesRegex(ValueError, "Hash"):
            read_journal(iter([*rows[:2], broken, *rows[3:]]))
        index = next(i for i, row in enumerate(rows) if row.get("events"))
        edited = json.loads(json.dumps(rows))
        edited[index]["events"][0]["kind"] = "tampered"
        with self.assertRaisesRegex(ValueError, "Sceau"):
            read_journal(iter(edited))
