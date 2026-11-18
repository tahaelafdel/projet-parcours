import asyncio
import tempfile
import unittest
from pathlib import Path

from backend.agents.combined import CombinedDecision
from backend.agents.decisions import Action, Proposal
from backend.agents.scheduler import Scheduler
from backend.api.app import decider, openjev_step
from backend.api.session import Live
from backend.config import load_run
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario


class Writer:
    model = "redacteur"

    def __init__(self, fail=False):
        self.fail = fail

    async def decide(self, context, allowed):
        if self.fail:
            raise ValueError("réponse illisible")
        choix = {
            "raison": "Mon voisin tousse, je préfère rester prudent.",
            "croyance": "inconnue",
            "prevenir": "personne",
            "message": "",
            "aller": "nulle_part",
        }
        return Proposal(Action.FOLLOW_ROUTINE, choix["raison"], {"choix": choix})


class Scorer:
    def __init__(self):
        self.contexts = []

    async def decide(self, context, allowed):
        self.contexts.append(context)
        return Proposal(Action.STAY_HOME, "Maximum du score OpenJEV", {"scores": {}})


class Combined(unittest.TestCase):
    def test_openjev_chooses_the_action_and_reads_the_reasoning(self):
        scorer = Scorer()
        provider = CombinedDecision(scorer, Writer())
        sim = Baseline(
            Scenario(
                load_run(Path("configs/runs/baseline.yaml")),
                Path("configs/scenarios/corvale_map.yaml"),
            )
        )
        with tempfile.TemporaryDirectory() as folder:
            live = Live(sim, None, Path(folder) / "m.sqlite3")
            live.paused = False
            agent = "parent_quartier_bas_01"
            live.assigned = {agent: "openjev+redacteur"}
            sim.clock.tick = 8
            try:
                accepted = asyncio.run(
                    openjev_step(live, Scheduler("sync"), provider, [agent])
                )
                live.update(advance=True, overrides=accepted)
                decision = live.frame["agents"][agent]["decision"]
            finally:
                live.repo.close()
        # L'action est celle d'OpenJEV, la raison celle du modèle local.
        self.assertEqual(decision["action"], "isoler")
        self.assertEqual(
            decision["reason"], "Mon voisin tousse, je préfère rester prudent."
        )
        self.assertIn("souvenirs_consultes", decision["choix"]) if decision[
            "choix"
        ] else None
        sent = scorer.contexts[0]
        self.assertEqual(sent.choices, ())
        self.assertTrue(any("Mon raisonnement" in fact for fact in sent.facts))

    def test_openjev_still_decides_when_the_writer_fails(self):
        provider = CombinedDecision(Scorer(), Writer(fail=True))
        from backend.agents.decisions import Context

        context = Context("a", 8, 8, 8, "parent", "domicile", False, False, "maintenir")
        proposal = asyncio.run(provider.decide(context, (Action.STAY_HOME,)))
        self.assertEqual(proposal.action, Action.STAY_HOME)
        self.assertNotIn("choix", proposal.evidence)

    def test_gateway_builds_the_combination(self):
        provider, label = decider({"model": "open-jev", "llm": "phi4-mini"})
        self.assertIsInstance(provider, CombinedDecision)
        self.assertEqual(label, "openjev+phi4-mini")


if __name__ == "__main__":
    unittest.main()
