import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.config import load_run

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/runs/smoke.yaml"


class M01(unittest.TestCase):
    def test_smoke_entry_point(self):
        result = subprocess.run(
            [sys.executable, "-B", "-m", "backend", "smoke"],
            cwd=ROOT,
            capture_output=True,
            check=True,
            text=True,
        )
        report = json.loads(result.stdout)
        self.assertEqual(
            (
                report["scenario"],
                report["tick"],
                report["active_agents"],
                report["llm_calls"],
            ),
            ("corvale", 1, 0, 0),
        )

    def test_rejects_bad_counts_and_parameter(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = Path(tmp) / "run.yaml"
            scenario = Path(tmp) / "scenario.yaml"
            scenario.write_text(
                (ROOT / "configs/scenarios/corvale.yaml").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            source = CONFIG.read_text(encoding="utf-8").replace(
                "../scenarios/corvale.yaml", scenario.as_posix()
            )
            source = source.replace(
                "../models/ollama.yaml",
                (ROOT / "configs/models/ollama.yaml").as_posix(),
            )
            path.write_text(
                source.replace("population: 60", "population: 59"), encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "total"):
                load_run(path)
            path.write_text(source, encoding="utf-8")
            scenario.write_text(
                scenario.read_text(encoding="utf-8").replace(
                    '"p_severe_per_infection": 0.10', '"p_severe_per_infection": 1.5'
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "p_severe_per_infection"):
                load_run(path)

    def test_model_location_and_duplicate_names(self):
        with patch.dict(
            os.environ,
            {
                "OLLAMA_MODELS": "models-locaux",
                "FIEVRE_SMALL_MODEL": "petit:test",
                "FIEVRE_LARGE_MODEL": "grand:test",
            },
        ):
            run = load_run(CONFIG)
            self.assertEqual(
                (run.models.store, run.models.small),
                (Path("models-locaux"), "petit:test"),
            )
            with patch.dict(os.environ, {"FIEVRE_LARGE_MODEL": "petit:test"}):
                with self.assertRaisesRegex(ValueError, "distincts"):
                    load_run(CONFIG)
