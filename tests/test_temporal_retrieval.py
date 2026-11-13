import json
from contextlib import closing
import tempfile
import unittest
from pathlib import Path

from backend.config import load_run
from backend.memory.repository import MemoryRepository
from backend.memory.session import ResidentMemory
from backend.simulation.baseline import Baseline, Event
from backend.simulation.world import Scenario

ROOT = Path(__file__).resolve().parents[1]


class Retrieval(unittest.TestCase):
    def test_temporal_scope_and_annotated_questions(self):
        with (
            tempfile.TemporaryDirectory(dir=ROOT) as tmp,
            closing(
                MemoryRepository(Path(tmp) / "memory.sqlite3", "qualification")
            ) as repo,
        ):
            repo.seed_corpus()
            repo.add(
                owner="alice",
                layer="episode",
                event="conversation-1",
                source="voisine",
                created=2,
                available=5,
                received=5,
                title="Compensation de boutique",
                text="La voisine parle de compensation pour sa boutique.",
                reliability=0.7,
            )
            cases = json.loads((ROOT / "data/corpus/questions.json").read_bytes())
            for case in cases:
                with self.subTest(case=case["id"]):
                    hits = repo.search(
                        case["agent"], case["query"], through_tick=case["tick"]
                    )
                    ids = [hit["source_event_id"] for hit in hits]
                    self.assertTrue(set(case["expected"]) <= set(ids), ids)
                    self.assertFalse(set(case["forbidden"]) & set(ids), ids)
                    self.assertTrue(
                        all(
                            h["source"] and h["available_from"] <= case["tick"]
                            for h in hits
                        )
                    )

    def test_old_conversation_changes_decision_after_reopening(self):
        run = load_run(ROOT / "configs/runs/baseline.yaml")
        sim = Baseline(Scenario(run, ROOT / "configs/scenarios/corvale_map.yaml"))
        agent = "commercant_quartier_haut_01"
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            db = Path(tmp) / "memory.sqlite3"
            repo = MemoryRepository(db, "test")
            memory = ResidentMemory(repo, sim)
            memory.receive(
                Event(
                    8,
                    "message",
                    agent,
                    {"source": "voisine", "claim": "contact_rapproche"},
                )
            )
            memory.summarize(24)
            repo.close()
            repo = MemoryRepository(db, "test")
            try:
                memory.repo = repo
                sim.clock.tick = 56
                reasons = {}
                decisions = list(sim.step(reasons.__setitem__, memory.recall))
                self.assertTrue(
                    any(
                        e.kind == "decision"
                        and e.agent_id == agent
                        and e.payload["action"] == "reduire"
                        for e in decisions
                    )
                )
                self.assertIn("reception:8:", reasons[agent])
                self.assertEqual(
                    memory.inspect(agent, 56)[0]["provenance"],
                    [f"reception:8:{agent}:voisine"],
                )
            finally:
                repo.close()
