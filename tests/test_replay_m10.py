import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.api.session import Live, packet
from backend.config import load_run
from backend.replay import Journal, read_journal
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario


class ReplayM10(unittest.TestCase):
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
