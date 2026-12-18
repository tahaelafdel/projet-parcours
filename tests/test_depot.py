"""Le dépôt contient les livrables demandés et le run enregistré se rejoue sans modèle."""

import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from backend.__main__ import main, replay

ROOT = Path(__file__).resolve().parents[1]


class Depot(unittest.TestCase):
    def test_livrables_presents(self):
        for path in (
            "README.md",
            "docs/architecture.md",
            "docs/architecture_complete.svg",
            "docs/architecture_decisions.md",
            "docs/contrat_evenements.md",
            "schemas/event-v2.json",
            "data/corpus/corvale.json",
            "data/replays/Corvale_modeles_4207.jsonl",
            "data/replays/Corvale_M10.jsonl",
            "docs/rapport_technique.md",
        ):
            self.assertTrue((ROOT / path).is_file(), path)

    def test_run_avec_modeles_rejoue_sans_appel(self):
        def refuse(*args, **kwargs):
            raise AssertionError("aucun appel réseau pendant le rejeu")

        with patch("socket.socket.connect", refuse):
            summary = replay(ROOT / "data/replays/Corvale_modeles_4207.jsonl")
        self.assertEqual(summary["frames"], 337)
        self.assertEqual(summary["tick"], 336)
        self.assertEqual(summary["population"], 60)
        self.assertEqual(summary["llm_decisions_replayed"], 504)
        self.assertEqual(summary["models"], ["gemma3:1b", "gemma3:4b"])

    def test_commande_replay(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(
                main(
                    ["replay", "--input", str(ROOT / "data/replays/Corvale_M10.jsonl")]
                ),
                0,
            )
        self.assertIn('"frames": 337', out.getvalue())
