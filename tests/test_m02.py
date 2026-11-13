import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from backend.config import load_run
from backend.simulation.baseline import Baseline
from backend.simulation.world import DiseaseState, Scenario

ROOT = Path(__file__).resolve().parents[1]
RUN = load_run(ROOT / "configs/runs/baseline.yaml")
MAP = ROOT / "configs/scenarios/corvale_map.yaml"


class M02(unittest.TestCase):
    def test_seir_uses_pretransition_states_and_real_contacts(self):
        run = replace(RUN, population=20)
        sim = Baseline(Scenario(run, MAP))
        sim.disease = dict(
            sim.disease,
            p_per_infectious_contact_tick=1,
            incubation_ticks=1,
            infectious_ticks=2,
        )
        infected = next(
            r
            for r in sim.world.residents.values()
            if r.state == DiseaseState.INFECTIOUS
        )
        susceptible = [
            r
            for r in sim.world.residents.values()
            if r.state == DiseaseState.SUSCEPTIBLE
        ]
        first, second = susceptible[:2]
        for resident in sim.world.residents.values():
            resident.location = resident.id
        first.location = infected.location
        sim.clock.advance()
        events = list(sim.interactions())
        self.assertEqual(
            [e.agent_id for e in events if e.kind == "exposure"], [first.id]
        )
        self.assertEqual(first.state, DiseaseState.EXPOSED)
        self.assertEqual(second.state, DiseaseState.SUSCEPTIBLE)
        first.location = second.location
        sim.clock.advance()
        self.assertFalse(any(e.kind == "exposure" for e in sim.interactions()))
        self.assertEqual(first.state, DiseaseState.INFECTIOUS)
        self.assertEqual(infected.state, DiseaseState.RECOVERED)
        sim.clock.advance()
        self.assertEqual(
            [e.agent_id for e in sim.interactions() if e.kind == "exposure"],
            [second.id],
        )
        self.assertEqual(sum(sim.curve_point()[k] for k in "SEIR"), 20)

    def test_sir_has_no_exposed_state(self):
        sim = Baseline(
            Scenario(replace(RUN, population=20, epidemic_model="sir_constant"), MAP)
        )
        sim.disease = dict(
            sim.disease,
            p_per_infectious_contact_tick=1,
            sir_contacts_per_resident_tick=100,
        )
        events = list(sim.step())
        self.assertTrue(
            any(e.kind == "health" and e.payload["to"] == "I" for e in events)
        )
        self.assertFalse(any(e.kind == "contact" for e in events))
        self.assertEqual(sim.curve_point()["E"], 0)

    def test_cli_is_reproducible_and_writes_curve_and_trajectory(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            root = Path(tmp)
            for i in range(2):
                env = dict(os.environ, PYTHONHASHSEED=str(i + 1))
                result = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        "-m",
                        "backend",
                        "baseline",
                        "--population",
                        "20",
                        "--resident",
                        "ouvrier_quartier_haut_01",
                        "--output",
                        str(root / str(i)),
                    ],
                    cwd=ROOT,
                    env=env,
                    check=True,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(json.loads(result.stdout)["llm_calls"], 0)
            for file in (
                "courbe.csv",
                "trajectoire.csv",
                "evenements.jsonl",
                "resume.json",
            ):
                self.assertEqual(
                    (root / "0" / file).read_bytes(),
                    (root / "1" / file).read_bytes(),
                    file,
                )
            with (root / "0/courbe.csv").open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 337)
            self.assertTrue(
                all(sum(int(row[key]) for key in "SEIR") == 20 for row in rows)
            )
            self.assertGreater(len({(r["E"], r["I"]) for r in rows}), 2)
            with (root / "0/trajectoire.csv").open(
                newline="", encoding="utf-8"
            ) as handle:
                track = list(csv.DictReader(handle))
            self.assertEqual(len(track), 337)
            self.assertGreater(len({row["location"] for row in track}), 1)
