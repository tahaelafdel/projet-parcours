import unittest
from pathlib import Path

from backend.api.app import apply_overrides
from backend.config import load_run


class Overrides(unittest.TestCase):
    def setUp(self):
        self.run = load_run(Path("configs/runs/baseline.yaml"))

    def test_population_seed_and_mode_replace_the_run(self):
        run = apply_overrides(self.run, {"population": 40, "seed": 7, "mode": "async"})
        self.assertEqual(run.population, 40)
        self.assertEqual(run.roles, {"rule": 40, "small": 0, "large": 0})
        self.assertEqual((run.seed, run.mode), (7, "async"))
        self.assertEqual(self.run.population, 60)

    def test_empty_overrides_keep_the_run(self):
        self.assertIs(apply_overrides(self.run, {"population": None}), self.run)

    def test_invalid_values_are_refused(self):
        with self.assertRaises(ValueError):
            apply_overrides(self.run, {"population": 1})
        with self.assertRaises(ValueError):
            apply_overrides(self.run, {"mode": "temps_reel"})


if __name__ == "__main__":
    unittest.main()
