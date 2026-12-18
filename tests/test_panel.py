"""Panel de modèles : répartition, OpenJEV partagé, dossier de preuve."""

import asyncio
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from backend.agents.combined import CombinedDecision
from backend.agents.decisions import Action, Proposal
from backend.agents.openjev_adapter import LIMIT, OpenJEV, fit
from backend.agents.scheduler import Scheduler
from backend.api.__main__ import parse_panel
from backend.api.app import openjev_step, panel_groups
from backend.api.session import Live
from backend.config import load_run
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario


def simulation(run="etendu"):
    return Baseline(
        Scenario(
            load_run(Path(f"configs/runs/{run}.yaml")),
            Path("configs/scenarios/corvale_map.yaml"),
        )
    )


class Writer:
    model = "redacteur"

    def __init__(self, action):
        self.action = action

    async def decide(self, context, allowed):
        choix = {
            "raison": "J'ai de la fièvre, je veux savoir si je suis malade.",
            "croyance": "contact_rapproche",
            "prevenir": "personne",
            "message": "",
            "aller": "nulle_part",
        }
        return Proposal(
            self.action, choix["raison"], {"choix": choix, "latency_ms": 120.0}
        )


class Scorer:
    def __init__(self):
        self.contexts = []

    async def decide(self, context, allowed):
        self.contexts.append((context, allowed))
        scores = {str(a): 1.0 / len(allowed) for a in allowed}
        action = Action.GET_TESTED if Action.GET_TESTED in allowed else allowed[0]
        return Proposal(
            action, "Maximum du score OpenJEV", {"scores": scores, "latency_ms": 900.0}
        )


class Panel(unittest.TestCase):
    def test_groups_are_disjoint_proportional_and_mixed(self):
        sim = simulation()
        groups = panel_groups(
            sim.world.residents,
            [("gemma3-1b", 30), ("llama3.2-3b", 20), ("phi4-mini", 10)],
        )
        sizes = {name: len(agents) for name, agents in groups.items()}
        self.assertEqual(sizes, {"gemma3-1b": 18, "llama3.2-3b": 12, "phi4-mini": 6})
        everyone = [agent for agents in groups.values() for agent in agents]
        self.assertEqual(len(everyone), len(set(everyone)))
        profiles = Counter(sim.world.residents[a].profile for a in groups["gemma3-1b"])
        self.assertGreaterEqual(len(profiles), 4)

    def test_panel_argument_is_checked(self):
        self.assertEqual(
            parse_panel("gemma3-1b:30,llama3.2-3b:20"),
            [("gemma3-1b", 30), ("llama3.2-3b", 20)],
        )
        for bad in ("gemma3-1b", "a:60,b:50", "a:10,a:10", "a:1,b:1,c:1,d:1"):
            with self.assertRaises(SystemExit):
                parse_panel(bad)

    def test_openjev_request_is_trimmed_but_keeps_the_reasoning(self):
        body = {
            "state": {
                "facts": ["Message de x à 8 h : « " + "bla " * 80 + "»"] * 6
                + ["Mon raisonnement : je me sens fiévreux."],
                "memories": ["souvenir " * 60] * 5,
            },
            "questions": {},
        }
        raw = fit(body)
        self.assertLessEqual(len(raw), LIMIT)
        self.assertIn("Mon raisonnement", raw.decode())

    def test_openjev_has_one_lock_for_all_models(self):
        scorer = OpenJEV("open-jev", 8791)
        self.assertIsNone(scorer.lock)

    def test_combined_decision_records_hint_agreement_and_evidence(self):
        sim = simulation()
        for _ in range(9):
            list(sim.step(lambda a, r: None))
        scorer = Scorer()
        provider = CombinedDecision(scorer, Writer(Action.GET_TESTED))
        agent = "voisin_quartier_bas_01"
        with tempfile.TemporaryDirectory() as folder:
            live = Live(sim, None, Path(folder) / "m.sqlite3")
            live.paused = False
            live.assigned = {agent: "openjev+redacteur"}
            live.evidence_path = Path(folder) / "preuves.jsonl"
            # Heure de décision suivante (16 h) : centre ouvert.
            for _ in range(7):
                live.update(advance=True)
            try:
                accepted = asyncio.run(
                    openjev_step(
                        live, Scheduler("sync"), provider, [agent], autonomy=True
                    )
                )
                live.update(advance=True, overrides=accepted)
                decision = live.frame["agents"][agent]["decision"]
                lines = live.evidence_path.read_text(encoding="utf-8").splitlines()
            finally:
                live.repo.close()
        context, allowed = scorer.contexts[0]
        self.assertIn(Action.GET_TESTED, allowed)
        self.assertTrue(any(f.startswith("Ce que j'envisage") for f in context.facts))
        self.assertEqual(decision["action"], "tester")
        proof = decision["preuve"]
        self.assertEqual(proof["modele"], "redacteur")
        self.assertTrue(proof["accord"])
        self.assertEqual(proof["verdict"], "accepte")
        self.assertIn("GET_TESTED", proof["scores"])
        self.assertEqual(proof["latences"]["decision_ms"], 900.0)
        self.assertEqual(json.loads(lines[0])["agent"], agent)


if __name__ == "__main__":
    unittest.main()
