"""Scénario « Corvale étendu » : nouvelles actions, effets moteur, contrat v3."""

import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path

from backend.agents.decisions import (
    Action,
    ActionValidator,
    Proposal,
    current_actions,
    world_context,
)
from backend.config import load_run
from backend.events.contract import validate
from backend.simulation.baseline import Baseline
from backend.simulation.world import DiseaseState, Scenario

MAP = Path("configs/scenarios/corvale_map.yaml")


def simulation(run="etendu"):
    return Baseline(Scenario(load_run(Path(f"configs/runs/{run}.yaml")), MAP))


def advance(sim, hours):
    events = []
    for _ in range(hours):
        events.extend(sim.step(lambda agent, reason: None))
    return events


class ActionsEtendues(unittest.TestCase):
    def test_classic_scenario_has_no_extended_action(self):
        sim = simulation("divisee")
        resident = next(iter(sim.world.residents.values()))
        context = world_context(sim, resident, "maintenir")
        self.assertFalse(sim.extended)
        self.assertEqual(context.available, ())
        self.assertNotIn(Action.GET_TESTED, current_actions(context))

    def test_new_places_are_on_the_map(self):
        sim = simulation()
        self.assertIn("pharmacie", sim.world.locations)
        self.assertIn("centre_depistage", sim.world.locations)
        self.assertEqual(
            sim.world.route("pharmacie", "centre_depistage")[0], "pharmacie"
        )

    def test_available_actions_follow_opening_hours_and_stock(self):
        sim = simulation()
        advance(sim, 9)  # 9 h : pharmacie, centre et marché ouverts
        resident = sim.world.residents["voisin_quartier_bas_01"]
        options = sim.available_actions(resident)
        for name in ("distance", "tester", "masque", "courses"):
            self.assertIn(name, options)
        sim.mask_stock = 0
        self.assertNotIn("masque", sim.available_actions(resident))
        advance(sim, 13)  # 22 h : tout est fermé
        options = sim.available_actions(resident)
        self.assertNotIn("tester", options)
        self.assertNotIn("courses", options)

    def test_tests_masks_and_help_happen_over_two_weeks(self):
        events = advance(simulation(), 14 * 24)
        kinds = Counter(event.kind for event in events)
        self.assertGreater(kinds["test"], 0)
        self.assertGreater(kinds["masque"], 0)
        decisions = Counter(e.payload["action"] for e in events if e.kind == "decision")
        self.assertIn("aider", decisions)

    def test_masks_and_distance_reduce_contact_intensity(self):
        sim = simulation()
        a, b = "voisin_quartier_bas_01", "parent_quartier_bas_01"
        self.assertEqual(sim.contact_factor(a, b), 1.0)
        sim.status(a)["masque_jusqu"] = sim.clock.tick + 10
        self.assertEqual(sim.contact_factor(a, b), 0.6)
        sim.status(b)["masque_jusqu"] = sim.clock.tick + 10
        self.assertEqual(sim.contact_factor(a, b), 0.4)
        sim.world.residents[a].action = "distance"
        self.assertEqual(sim.contact_factor(a, b), 0.2)

    def test_known_positive_isolates_by_rule(self):
        sim = simulation()
        resident = sim.world.residents["voisin_quartier_bas_01"]
        sim.status(resident.id)["positif"] = sim.clock.tick
        self.assertEqual(sim.rule(resident)[0], "isoler")

    def test_infectious_resident_goes_to_test_when_open(self):
        sim = simulation()
        advance(sim, 9)
        resident = sim.world.residents["voisin_quartier_bas_01"]
        resident.state = DiseaseState.INFECTIOUS
        self.assertEqual(sim.rule(resident)[0], "tester")
        resident.action = "tester"
        self.assertEqual(sim.destination(resident, 9 * 60), "centre_depistage")

    def test_validator_accepts_extended_action_only_when_available(self):
        sim = simulation()
        advance(sim, 9)
        resident = sim.world.residents["voisin_quartier_bas_01"]
        context = world_context(sim, resident, "maintenir")
        allowed = current_actions(context)
        proposal = Proposal(Action.BUY_MASK, "Je veux un masque.", {})
        self.assertEqual(
            ActionValidator().validate(proposal, context, allowed, context),
            Action.BUY_MASK,
        )
        closed = replace(context, available=())
        with self.assertRaises(ValueError):
            ActionValidator().validate(proposal, context, allowed, closed)

    def test_interventions_open_masks_and_tests(self):
        sim = simulation()
        sim.testing_campaign()
        self.assertTrue(sim.open_at("centre_depistage", 2 * 60))
        sim.distribute_masks()
        self.assertGreater(sim.distribution_until, sim.clock.tick)

    def test_v3_contract_accepts_new_events(self):
        base = {
            "schema_version": 3,
            "event_id": "run:1",
            "run_id": "run",
            "seq": 1,
            "simulated_at": 3600,
            "processed_at": "2026-11-27T10:00:00Z",
            "agent_id": "voisin_quartier_bas_01",
        }
        validate(
            base
            | {
                "type": "test",
                "payload": {"result": "positif", "location": "centre_depistage"},
            }
        )
        validate(
            base
            | {
                "type": "masque",
                "payload": {
                    "location": "pharmacie",
                    "stock_restant": 3,
                    "source": "achat",
                },
            }
        )
        with self.assertRaises(Exception):
            validate(
                base
                | {
                    "schema_version": 2,
                    "type": "test",
                    "payload": {"result": "positif", "location": "x"},
                }
            )


if __name__ == "__main__":
    unittest.main()
