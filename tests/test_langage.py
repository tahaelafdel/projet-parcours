import asyncio
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from backend.agents.decisions import Action, Proposal
from backend.agents.language import interpret, role_exit
from backend.agents.scheduler import Scheduler
from backend.api.app import decision_context, openjev_step
from backend.api.session import Live
from backend.config import load_run
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario


class Writer:
    """Fournisseur scripté qui rédige un message."""

    def __init__(self, target, message, croyance="inconnue"):
        self.choix = {
            "raison": "Je préviens mon voisin.",
            "croyance": croyance,
            "prevenir": target,
            "message": message,
            "aller": "nulle_part",
        }

    async def decide(self, context, allowed):
        return Proposal(
            Action.FOLLOW_ROUTINE, self.choix["raison"], {"choix": self.choix}
        )


class Language(unittest.TestCase):
    def test_interpretation_reads_the_text(self):
        self.assertEqual(
            interpret("Il paraît que l'eau du puits rend malade."), "puits"
        )
        self.assertEqual(
            interpret("Garde tes distances, ça passe par les contacts rapprochés."),
            "contact_rapproche",
        )
        self.assertIsNone(interpret("Fais attention à toi en ce moment."))
        self.assertIsNone(interpret("Le puits ou les contacts, on ne sait pas."))

    def test_role_exit_is_detected(self):
        self.assertIsNotNone(
            role_exit("En tant qu'IA, je ne peux pas avoir d'opinion.")
        )
        self.assertIsNotNone(
            role_exit("Consultez un médecin pour plus d'informations.")
        )
        self.assertIsNone(role_exit("Je ferme la boutique plus tôt aujourd'hui."))


class WrittenMessages(unittest.TestCase):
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
        self.sender = "commercant_quartier_bas_01"
        self.friend = sorted(sim.world.social[self.sender])[0]
        self.live.assigned = {self.sender: "test"}
        sim.clock.tick = 8

    def tearDown(self):
        self.live.repo.close()
        self.folder.cleanup()

    def send(self, message):
        accepted = asyncio.run(
            openjev_step(
                self.live,
                Scheduler("sync"),
                Writer(self.friend, message),
                [self.sender],
                autonomy=True,
            )
        )
        self.live.update(advance=True, overrides=accepted)
        return self.live.frame["agents"][self.sender]["decision"]["choix"]

    def test_clear_message_reaches_a_rule_based_neighbour(self):
        choix = self.send("On dit que c'est l'eau du puits qui rend malade.")
        self.assertEqual(choix["cause_transmise"], "puits")
        memories = self.live.repo.visible(self.friend, 9, ("episode",))
        self.assertTrue(any("eau du puits" in row["text"] for row in memories))
        # Le voisin à règles (confiance 0,40) adopte la rumeur du puits.
        friend = self.live.sim.world.residents[self.friend]
        self.assertEqual(friend.beliefs["cause_presumee"], "puits")
        self.assertEqual(self.live.language["beliefs_after_written"], 1)

    def test_vague_message_transmits_nothing(self):
        choix = self.send("Prends soin de toi, les temps sont durs.")
        self.assertEqual(choix["cause_transmise"], "aucune")
        friend = self.live.sim.world.residents[self.friend]
        self.assertEqual(friend.beliefs["cause_presumee"], "inconnue")
        self.assertEqual(self.live.language["messages_vague"], 1)

    def test_out_of_role_message_is_not_delivered(self):
        choix = self.send("En tant qu'IA, je vous recommande la prudence.")
        self.assertIn("message_refuse", choix)
        self.assertEqual(self.live.language["role_exits"], 1)
        self.assertFalse(self.live.inbox.get(self.friend))

    def test_model_driven_recipient_reads_the_text_and_decides(self):
        self.live.assigned[self.friend] = "test"
        self.live.sim.autonomous.add(self.friend)
        self.send("On dit que c'est l'eau du puits qui rend malade.")
        friend = self.live.sim.world.residents[self.friend]
        # Pas d'adoption automatique : il lit le message et décidera lui-même.
        self.assertEqual(friend.beliefs["cause_presumee"], "inconnue")
        context = decision_context(self.live, self.friend, autonomy=True)
        self.assertTrue(any("eau du puits" in fact for fact in context.facts))
        self.assertIn("puits", dict(context.choices)["croyance"])


class WordOfMouth(unittest.TestCase):
    def run_scenario(self, name, seed):
        run = replace(load_run(Path(f"configs/runs/{name}.yaml")), seed=seed)
        sim = Baseline(Scenario(run, Path("configs/scenarios/corvale_map.yaml")))
        with tempfile.TemporaryDirectory() as folder:
            live = Live(sim, None, Path(folder) / "m.sqlite3")
            for _ in range(120):
                live.update(advance=True)
            curve = [point["consensus"] for point in live.frame["curve"]]
            live.repo.close()
        return curve

    def test_delivery_depends_on_the_seed(self):
        self.assertNotEqual(
            self.run_scenario("divisee", 1), self.run_scenario("divisee", 2)
        )

    def test_same_seed_is_reproducible(self):
        self.assertEqual(
            self.run_scenario("divisee", 1), self.run_scenario("divisee", 1)
        )


if __name__ == "__main__":
    unittest.main()
