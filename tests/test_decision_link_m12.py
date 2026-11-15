import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from backend.agents.decisions import Action, Proposal, current_actions, world_context
from backend.api.session import Live
from backend.config import load_run
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario


class DecisionLink(unittest.TestCase):
    def decisions(self, believes, override):
        with tempfile.TemporaryDirectory() as folder:
            sim = Baseline(
                Scenario(
                    replace(load_run(Path("configs/runs/baseline.yaml")), seed=4207),
                    Path("configs/scenarios/corvale_map.yaml"),
                )
            )
            sim.clock.tick = 8
            agent = sim.world.residents["parent_quartier_haut_01"]
            if believes:
                agent.beliefs["cause_presumee"] = "contact_rapproche"
            live = Live(sim, None, Path(folder) / "m.sqlite3")
            seen = []
            record = live.indicators.record
            live.indicators.record = lambda event, resident: (
                seen.append(event.payload) if event.kind == "decision" else None,
                record(event, resident),
            )[1]
            overrides = {}
            if override:
                context = world_context(sim, agent, agent.action)
                allowed = current_actions(context)
                overrides[agent.id] = (
                    Proposal(Action.STAY_HOME, "texte libre", {}),
                    context,
                    allowed,
                )
            live.update(advance=True, overrides=overrides)
            live.repo.close()
            return next(p for p in seen if p.get("agent") == agent.id)

    def test_accepted_model_decision_is_tagged_and_linked(self):
        payload = self.decisions(True, True)
        self.assertEqual(payload["decided_by"], "model")
        self.assertEqual(payload["rule_source"], "belief")

    def test_model_decision_without_the_belief_is_not_linked(self):
        payload = self.decisions(False, True)
        self.assertEqual(payload["decided_by"], "model")
        self.assertNotIn("rule_source", payload)

    def test_rule_decision_is_tagged_rules(self):
        self.assertEqual(self.decisions(True, False)["decided_by"], "rules")


if __name__ == "__main__":
    unittest.main()
