"""Vérifications autonomes du cadrage M00 ; aucun moteur de simulation."""

import json
import math
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "configs" / "scenarios"
DISTRICTS = {"haut": 5, "bas": 5}


def confirmation(initial, daily, relays):
    """Oracle du dossier M00 pour un seul récit dans les cas artificiels."""
    if 10 * initial >= 7 * sum(DISTRICTS.values()):
        return None
    for end in range(3, 8):
        window = [daily.get(day, {}) for day in range(end - 2, end + 1)]
        if all(
            10 * sum(counts.values()) >= 7 * sum(DISTRICTS.values())
            and all(10 * counts.get(q, 0) >= 6 * n for q, n in DISTRICTS.items())
            for counts in window
        ) and all(relays.get(q, end) <= end - 2 for q in DISTRICTS):
            return end
    return None


class M00(unittest.TestCase):
    def test_scenario_references_and_allocation(self):
        base = json.loads((SCENARIOS / "corvale.yaml").read_text(encoding="utf-8"))
        profiles = base["profiles"]
        self.assertEqual(
            sum(
                base["districts"][f"quartier_{q}"]["households"] * 2 for q in DISTRICTS
            ),
            base["population"],
        )
        for q in DISTRICTS:
            self.assertEqual(sum(p[q] for p in profiles), 30)
        ids = set()
        for profile in profiles:
            self.assertEqual(
                profile["haut"] + profile["bas"],
                sum(profile[k] for k in ("rule", "small", "large")),
            )
            self.assertIn(
                profile["routine"], set(base["places"]) | {"domicile", "quartier"}
            )
            for q in DISTRICTS:
                ids.update(
                    f"{profile['id']}_quartier_{q}_{i:02}"
                    for i in range(1, profile[q] + 1)
                )
        self.assertEqual(len(ids), base["population"])
        self.assertEqual(
            [sum(p[k] for p in profiles) for k in ("rule", "small", "large")],
            [42, 12, 6],
        )
        self.assertEqual(len(set(base["disease"]["initial_infectious"])), 2)
        self.assertTrue(set(base["disease"]["initial_infectious"]) <= ids)
        self.assertEqual(
            set(base["places"]),
            {"marche", "ecole", "atelier", "dispensaire", "puits", "conseil_municipal"},
        )
        for place in base["places"].values():
            self.assertIn(place["district"], base["districts"])
        self.assertTrue(base["fictional"])
        for parameter in ("p_per_infectious_contact_tick", "p_severe_per_infection"):
            self.assertTrue(0 < base["disease"][parameter] < 1)
        for event in base["events"]:
            self.assertIn(event["day"], range(1, base["clock"]["days"] + 1))
            self.assertIn(event["hour"], range(24))

    def test_paired_experiments_and_budget(self):
        matrix = json.loads(
            (SCENARIOS / "matrice_m00.yaml").read_text(encoding="utf-8")
        )
        base = json.loads((SCENARIOS / matrix["base"]).read_text(encoding="utf-8"))
        self.assertEqual(len(matrix["seeds"]), 5)
        self.assertEqual(len(set(matrix["seeds"])), 5)
        self.assertEqual(matrix["minimum"], ["A", "B"])
        self.assertEqual(len(matrix["minimum"]) * len(matrix["seeds"]), 10)
        self.assertEqual(len(set(matrix["substreams"])), 4)
        initial = {
            "bulletin_day": next(
                e["day"] for e in base["events"] if e["id"] == "bulletin_dispensaire"
            ),
            "merchant_aid": next(
                e["aid"] for e in base["events"] if e["id"] == "conseil_aide"
            ),
        }

        def condition(name):
            values = dict(matrix["conditions"][name])
            parent = values.pop("inherits", None)
            return (condition(parent) if parent else initial) | values

        self.assertEqual(set(matrix["hypotheses"]), {f"H{i}" for i in range(1, 7)})
        self.assertEqual(condition("A")["policy"], "rules")
        self.assertEqual(condition("B")["policy"], "hybrid")
        protocol = (ROOT / "docs" / "scientific_protocol.md").read_text(
            encoding="utf-8"
        )
        for hyp, contrast in matrix["hypotheses"].items():
            control, treatment = (
                condition(contrast["control"]),
                condition(contrast["treatment"]),
            )
            self.assertEqual(
                {
                    k
                    for k in control.keys() | treatment.keys()
                    if control.get(k) != treatment.get(k)
                },
                {contrast["factor"]},
            )
            row = next(
                line for line in protocol.splitlines() if line.startswith(f"| {hyp} ")
            )
            for side in ("control", "treatment"):
                self.assertIn(f"`{contrast[side]}`", row)

        attempts = (
            sum(p["small"] + p["large"] for p in base["profiles"])
            * base["clock"]["days"]
            * matrix["max_llm_attempts_per_agent_day"]
        )
        self.assertEqual(attempts, 504)
        self.assertEqual(
            attempts
            * (
                matrix["max_input_tokens_per_attempt"]
                + matrix["max_output_tokens_per_attempt"]
            ),
            580_608,
        )
        self.assertEqual(matrix["initial_authorized_experiment_calls"], 0)

    def test_measured_wall_clock_envelope(self):
        matrix = json.loads(
            (SCENARIOS / "matrice_m00.yaml").read_text(encoding="utf-8")
        )
        evidence = ROOT / "docs" / "historique" / "mesures_m00"
        bench = json.loads((evidence / "inference.json").read_text(encoding="utf-8"))
        overhead = json.loads(
            (evidence / "hors_inference.json").read_text(encoding="utf-8")
        )
        self.assertEqual(len(bench["wave_seconds"]), 4)
        self.assertEqual(
            sum(len(m["samples"]) + 1 for m in bench["models"].values()), 74
        )
        self.assertEqual(len(overhead["runs"]), 3)
        self.assertTrue(all(r["inference_calls"] == 0 for r in overhead["runs"]))
        fixed = max(r["seconds"] for r in overhead["runs"])
        budgeted = 0
        for size, count in (("1b", 12), ("4b", 6)):
            data = bench["models"][size]
            samples = data["samples"]
            self.assertEqual(len(samples), 4 * count)
            self.assertEqual({s["wave"] for s in samples}, {1, 2, 3, 4})
            self.assertEqual(sum(s["stress"] for s in samples), 4)
            self.assertTrue(
                all(
                    s["input_tokens"] <= 1024 and s["output_tokens"] <= 128
                    for s in samples
                )
            )
            self.assertTrue(
                all(
                    (s["input_tokens"], s["output_tokens"]) == (1024, 128)
                    for s in samples
                    if s["stress"]
                )
            )
            times = sorted(s["seconds"] for s in samples)
            self.assertEqual(
                data["p95_seconds"], times[math.ceil(0.95 * len(times)) - 1]
            )
            fixed += data["ready_seconds"] + data["cold"]["seconds"]
            budgeted += 28 * count * data["p95_seconds"]
        expected = 900 * math.ceil(
            (fixed + max(budgeted, 28 * max(bench["wave_seconds"]))) / 900
        )
        self.assertEqual(matrix["wall_clock_cap_seconds"], expected)

    def test_all_requirements_once(self):
        text = (ROOT / "docs" / "requirements.md").read_text(encoding="utf-8")
        ids = re.findall(r"^\| ([A-F]\d+) \|", text, re.M)
        expected = [
            f"{letter}{i}"
            for letter, count in zip("ABCDEF", (6, 4, 8, 3, 5, 6))
            for i in range(1, count + 1)
        ]
        self.assertEqual(ids, expected)

    def test_early_wrong_consensus_and_non_emergence(self):
        spread = {day: {"haut": 4, "bas": 4} for day in range(3, 6)}
        relays = {"haut": 3, "bas": 3}
        self.assertEqual(confirmation(0, spread, relays), 5)
        self.assertIsNone(
            confirmation(
                0,
                {d + 3: counts for d, counts in spread.items()},
                {"haut": 6, "bas": 6},
            )
        )
        self.assertIsNone(confirmation(0, spread, {}))
        self.assertIsNone(confirmation(7, spread, relays))
        self.assertIsNone(confirmation(0, {3: spread[3], 4: spread[4]}, relays))
        self.assertIsNone(
            confirmation(0, {d: {"haut": 5, "bas": 2} for d in spread}, relays)
        )
        self.assertEqual(
            confirmation(0, {d: {"haut": 4, "bas": 3} for d in spread}, relays), 5
        )


if __name__ == "__main__":
    unittest.main()
