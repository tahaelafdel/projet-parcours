import asyncio
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from backend.agents.decisions import Action, Proposal
from backend.agents.scheduler import Scheduler
from backend.agents.chat_model import ChatDecision
from backend.agents.openjev_adapter import OpenJEV
from backend.api.app import decider, openjev_agents, openjev_step
from backend.api.session import Live
from backend.config import load_run
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario


class FakeOpenJEV:
    def __init__(self):
        self.calls = 0

    async def decide(self, context, allowed):
        self.calls += 1
        return Proposal(Action.STAY_HOME, "Maximum du score OpenJEV", {"scores": {}})


class OpenJEVGateway(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        sim = Baseline(
            Scenario(
                load_run(Path("configs/runs/baseline.yaml")),
                Path("configs/scenarios/corvale_map.yaml"),
            )
        )
        self.live = Live(sim, None, Path(self.folder.name) / "m.sqlite3")

    def tearDown(self):
        self.live.repo.close()
        self.folder.cleanup()

    def test_selection_spans_profiles(self):
        residents = self.live.sim.world.residents
        chosen = openjev_agents(residents, 18)
        self.assertEqual(len(chosen), 18)
        self.assertGreater(len(Counter(residents[a].profile for a in chosen)), 3)
        self.assertEqual(len(openjev_agents(residents, 0)), len(residents))

    def test_wave_runs_only_at_decision_hours_and_applies(self):
        provider = FakeOpenJEV()
        agents = openjev_agents(self.live.sim.world.residents, 4)
        scheduler = Scheduler("sync")
        self.live.sim.clock.tick = 3
        self.assertEqual(
            asyncio.run(openjev_step(self.live, scheduler, provider, agents)), {}
        )
        self.live.sim.clock.tick = 8
        self.live.paused = False
        accepted = asyncio.run(openjev_step(self.live, scheduler, provider, agents))
        self.assertEqual(provider.calls, 4)
        self.assertEqual(set(accepted), set(agents))
        self.live.assigned = dict.fromkeys(agents, "openjev")
        self.live.update(advance=True, overrides=accepted)
        for agent in agents:
            self.assertEqual(self.live.frame["agents"][agent]["provider"], "openjev")
            self.assertEqual(
                self.live.frame["agents"][agent]["decision"]["reason"],
                "Maximum du score OpenJEV",
            )

    def test_pause_keeps_decisions_already_made(self):
        live = self.live
        agents = openjev_agents(live.sim.world.residents, 4)

        class PausingOpenJEV(FakeOpenJEV):
            async def decide(self, context, allowed):
                proposal = await super().decide(context, allowed)
                if self.calls == 2:
                    live.paused = True
                return proposal

        provider = PausingOpenJEV()
        scheduler = Scheduler("sync")
        progress = {}
        live.sim.clock.tick = 8
        live.paused = False
        first = asyncio.run(
            openjev_step(live, scheduler, provider, agents, progress=progress)
        )
        self.assertEqual(len(first), 2)
        live.paused = False
        accepted = asyncio.run(
            openjev_step(live, scheduler, provider, agents, progress=progress)
        )
        self.assertEqual(provider.calls, 4)
        self.assertEqual(set(accepted), set(agents))
        live.sim.clock.tick = 16
        asyncio.run(openjev_step(live, scheduler, provider, agents, progress=progress))
        self.assertEqual(provider.calls, 8)


class Deciders(unittest.TestCase):
    def test_decider_builds_openjev_or_gpu_model(self):
        provider, label = decider({"model": "open-jev"})
        self.assertIsInstance(provider, OpenJEV)
        self.assertEqual(label, "openjev")
        provider, label = decider({"llm": "phi4-mini"})
        self.assertIsInstance(provider, ChatDecision)
        self.assertEqual((label, provider.port), ("phi4-mini", 18903))


if __name__ == "__main__":
    unittest.main()
