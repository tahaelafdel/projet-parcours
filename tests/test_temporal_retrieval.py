import asyncio
import json
from contextlib import closing
import tempfile
import unittest
from unittest.mock import AsyncMock, patch
from pathlib import Path

from backend.config import load_run
from backend.agents.benchmark_m07 import StructuredBenchmark
from backend.agents.decisions import Action
from backend.agents.providers.llamacpp import Generation
from backend.api.app import decision_context
from backend.api.session import Live
from backend.agents.scheduler import Scheduler
from experiments.hybrid import allocate, wave
from backend.memory.repository import MemoryRepository
from backend.memory.session import ResidentMemory
from backend.simulation.baseline import Baseline, Event
from backend.simulation.world import Scenario

ROOT = Path(__file__).resolve().parents[1]


class Retrieval(unittest.TestCase):
    def test_hybrid_prompts_do_not_reveal_unobserved_service_state(self):
        async def check():
            run = load_run(ROOT / "configs/runs/baseline.yaml")
            sim = Baseline(Scenario(run, ROOT / "configs/scenarios/corvale_map.yaml"))
            with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
                live = Live(sim, None, Path(tmp) / "memory.sqlite3")
                schedulers = {size: Scheduler("sync") for size in ("small", "large")}
                models = {
                    size: {"model": size, "port": 1, "sha256": "test"}
                    for size in schedulers
                }
                allocation = allocate(sim.world.residents, sim.data["profiles"])
                generated = AsyncMock(
                    return_value=Generation('{"action":"FOLLOW_ROUTINE"}', 10, 5, 1)
                )
                try:
                    agent = next(
                        key for key, size in allocation.items() if size != "rule"
                    )
                    live.repo.add(
                        owner=agent,
                        layer="episode",
                        event="observation-test",
                        source="test",
                        created=0,
                        available=0,
                        received=0,
                        title="bulletin",
                        text="OBSERVATION_COURANTE",
                        reliability=1,
                    )
                    with patch(
                        "backend.agents.providers.llamacpp.LlamaCpp.generate", generated
                    ):
                        await wave(live, schedulers, models, allocation)
                        first = [call.args[0] for call in generated.await_args_list]
                        generated.reset_mock()
                        sim.market_closed = True
                        sim.data["places"]["dispensaire"]["open_hours"] = [0, 24]
                        await wave(live, schedulers, models, allocation)
                        second = [call.args[0] for call in generated.await_args_list]
                    self.assertEqual(first, second)
                    self.assertEqual(len(first), 18)
                    self.assertTrue(
                        all("market_open" not in prompt for prompt in first)
                    )
                    self.assertTrue(
                        all("care_accessible" not in prompt for prompt in first)
                    )
                    generated.reset_mock()
                    with (
                        patch(
                            "backend.agents.providers.llamacpp.LlamaCpp.generate",
                            generated,
                        ),
                        patch.object(
                            live.repo,
                            "search",
                            side_effect=AssertionError("Recherche interdite"),
                        ),
                    ):
                        await wave(
                            live, schedulers, models, allocation, retrieval=False
                        )
                    ablated = [call.args[0] for call in generated.await_args_list]
                    self.assertEqual(len(ablated), 18)
                    for prompt in ablated:
                        payload = json.loads(
                            prompt.split("\n", 2)[2].split("<end_of_turn>", 1)[0]
                        )
                        self.assertEqual(payload["context"]["memories"], [])
                        if payload["context"]["agent"] == agent:
                            self.assertEqual(
                                payload["context"]["facts"], ["OBSERVATION_COURANTE"]
                            )
                finally:
                    for scheduler in schedulers.values():
                        await scheduler.close()
                    live.repo.close()

        asyncio.run(check())

    def test_prompt_excludes_private_future_and_other_run_memories(self):
        run = load_run(ROOT / "configs/runs/baseline.yaml")
        sim = Baseline(Scenario(run, ROOT / "configs/scenarios/corvale_map.yaml"))
        agent = "commercant_quartier_bas_01"
        other = "parent_quartier_haut_01"
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = Path(tmp) / "memory.sqlite3"
            live = Live(sim, None, path)
            try:

                def add(repo, owner, name, available):
                    repo.add(
                        owner=owner,
                        layer="episode",
                        event=name,
                        source="test",
                        created=available,
                        available=available,
                        received=available,
                        title="bulletin contacts boutique",
                        text=name,
                        reliability=1,
                    )

                add(live.repo, agent, "SOUVENIR_PROPRE", 0)
                add(live.repo, other, "SECRET_AUTRE", 0)
                add(live.repo, agent, "SECRET_FUTUR", 4)
                with closing(MemoryRepository(path, "autre_run")) as another:
                    add(another, agent, "SECRET_AUTRE_RUN", 0)
                context = decision_context(live, agent)
                provider = StructuredBenchmark("test", 1)
                provider.provider.generate = AsyncMock(
                    return_value=Generation('{"action":"FOLLOW_ROUTINE"}', 10, 5, 1)
                )
                asyncio.run(provider.decide(context, (Action.FOLLOW_ROUTINE,)))
                self.assertEqual(
                    provider.provider.generate.await_args.kwargs["max_tokens"], 32
                )
                prompt = provider.provider.generate.await_args.args[0]
                self.assertIn("SOUVENIR_PROPRE", prompt)
                for secret in ("SECRET_AUTRE", "SECRET_FUTUR", "SECRET_AUTRE_RUN"):
                    self.assertNotIn(secret, prompt)
                self.assertNotIn(
                    "Les contacts rapprochés sont la cause retenue", prompt
                )
                self.assertEqual((context.tick, context.observed_through), (0, 0))
            finally:
                live.repo.close()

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
