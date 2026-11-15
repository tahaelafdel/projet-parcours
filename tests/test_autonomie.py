import asyncio
import tempfile
import unittest
from pathlib import Path

from backend.agents.decisions import Action, Proposal
from backend.agents.scheduler import Scheduler
from backend.api.app import decision_context, openjev_step
from backend.api.session import Live
from backend.config import load_run
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario


class Scripted:
    """Fournisseur qui renvoie des choix fixés, pour tester la validation."""

    def __init__(self, action, **choix):
        self.action = action
        self.choix = choix
        self.contexts = []

    async def decide(self, context, allowed):
        self.contexts.append(context)
        choix = {"raison": "Je reste prudent."} | self.choix
        return Proposal(self.action, choix["raison"], {"choix": choix})


class Autonomy(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        sim = Baseline(
            Scenario(
                load_run(Path("configs/runs/baseline.yaml")),
                Path("configs/scenarios/corvale_map.yaml"),
            )
        )
        self.live = Live(sim, None, Path(self.folder.name) / "m.sqlite3")
        self.live.paused = False
        self.agent = "commercant_quartier_bas_01"
        self.live.assigned = {self.agent: "test"}

    def tearDown(self):
        self.live.repo.close()
        self.folder.cleanup()

    def decide(self, provider):
        self.live.sim.clock.tick = 8
        accepted = asyncio.run(
            openjev_step(self.live, Scheduler("sync"), provider, [self.agent])
        )
        self.live.update(advance=True, overrides=accepted)
        return self.live.frame["agents"][self.agent]

    def test_belief_without_received_message_is_refused(self):
        choices = dict(self.live.choices_for(self.agent, 8))
        self.assertNotIn("puits", choices["croyance"])
        before = self.live.sim.world.residents[self.agent].beliefs["cause_presumee"]
        agent = self.decide(
            Scripted(
                Action.FOLLOW_ROUTINE,
                croyance="puits",
                prevenir="personne",
                aller="nulle_part",
            )
        )
        self.assertEqual(agent["beliefs"]["cause_presumee"], before)
        self.assertEqual(agent["decision"]["choix"].get("croyance_refusee"), "puits")

    def test_received_claim_can_be_adopted_and_shared(self):
        live = self.live
        live.observe(
            live.sim.broadcast(
                {"id": "rumeur_test", "claim": "puits", "audience": "commercant"}
            ),
            [],
        )
        friend = sorted(live.sim.world.social[self.agent])[0]
        self.assertIn("puits", dict(live.choices_for(self.agent, 8))["croyance"])
        agent = self.decide(
            Scripted(
                Action.REDUCE_CONTACTS,
                croyance="puits",
                prevenir=friend,
                aller="nulle_part",
            )
        )
        self.assertEqual(agent["beliefs"]["cause_presumee"], "puits")
        self.assertEqual(agent["decision"]["choix"]["prevenu"], friend)
        received = live.repo.visible(friend, 9, ("episode",))
        self.assertTrue(
            any(r["source"].startswith("alerte:" + self.agent) for r in received)
        )

    def test_chosen_place_guides_the_next_moves(self):
        agent = self.decide(
            Scripted(
                Action.FOLLOW_ROUTINE,
                croyance="inconnue",
                prevenir="personne",
                aller="puits",
            )
        )
        self.assertEqual(agent["decision"]["choix"]["lieu"], "puits")
        resident = self.live.sim.world.residents[self.agent]
        self.assertEqual(self.live.sim.destination(resident, 9 * 60), "puits")

    def test_place_conflicting_with_staying_home_is_refused(self):
        agent = self.decide(
            Scripted(
                Action.STAY_HOME,
                croyance="inconnue",
                prevenir="personne",
                aller="puits",
            )
        )
        self.assertEqual(agent["decision"]["choix"].get("lieu_refuse"), "puits")

    def test_decision_is_remembered_and_shown_next_time(self):
        provider = Scripted(
            Action.REDUCE_CONTACTS,
            croyance="inconnue",
            prevenir="personne",
            aller="nulle_part",
            raison="Le marché est trop plein.",
        )
        self.decide(provider)
        memories = self.live.repo.visible(self.agent, 9, ("episode",))
        self.assertTrue(any("Le marché est trop plein." in r["text"] for r in memories))
        context = decision_context(self.live, self.agent, autonomy=True)
        self.assertTrue(any("Ma dernière décision" in fact for fact in context.facts))

    def test_choices_never_offer_future_knowledge(self):
        # Une affirmation reçue à 20 h n'est pas proposée pour une décision de 8 h.
        live = self.live
        live.claims[self.agent] = {"puits": ("rumeur_tardive", 20)}
        self.assertNotIn("puits", dict(live.choices_for(self.agent, 8))["croyance"])
        self.assertIn("puits", dict(live.choices_for(self.agent, 20))["croyance"])


if __name__ == "__main__":
    unittest.main()
