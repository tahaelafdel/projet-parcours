import asyncio
import unittest
from dataclasses import replace
from types import SimpleNamespace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from backend.api.app import scheduled_step
from backend.api.session import Live
from backend.config import load_run
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario

from backend.agents.decisions import Action, Context, Proposal
from backend.agents.scheduler import Request, Scheduler


class M08(unittest.TestCase):
    def test_live_private_bulletin_visible_only_after_reception(self):
        async def run():
            config = load_run(Path("configs/runs/baseline.yaml"))
            sim = Baseline(Scenario(config, Path("configs/scenarios/corvale_map.yaml")))
            with TemporaryDirectory(dir=Path.cwd()) as directory:
                session = Live(sim, None, Path(directory) / "memory.sqlite3")
                scheduler = Scheduler("sync")
                agent = "commercant_quartier_bas_01"
                profiles = {agent: {"size": "small", "allowed": ["reduire"]}}
                models = {"small": {"model": "test", "port": 1}}
                seen = []

                async def decide(context, allowed):
                    seen.extend(context.memories)
                    return Proposal(Action.REDUCE_CONTACTS, "test", {})

                try:
                    session.repo.add(
                        owner=agent,
                        layer="episode",
                        event="bulletin-test",
                        source="dispensaire",
                        created=0,
                        available=16,
                        received=16,
                        title="Bulletin privé",
                        text="bulletin privé Corvale",
                        reliability=1,
                    )
                    with patch(
                        "backend.api.app.StructuredBenchmark",
                        return_value=SimpleNamespace(decide=decide),
                    ):
                        sim.clock.tick = 8
                        result, submitted = await scheduled_step(
                            session, scheduler, models, profiles, {}, 0
                        )
                        self.assertEqual((result, submitted), ({}, 0))
                        sim.clock.tick = 16
                        result, submitted = await scheduled_step(
                            session, scheduler, models, profiles, {}, submitted
                        )
                        self.assertIn(agent, result)
                        self.assertIn("bulletin privé Corvale", seen)
                        session.update(advance=True, overrides=result)
                        self.assertEqual(
                            session.frame["agents"][agent]["action"], "reduire"
                        )
                finally:
                    await scheduler.close()
                    session.repo.close()

        asyncio.run(run())

    def test_sync_order_and_future_rejection(self):
        async def run():
            scheduler = Scheduler("sync")
            a = Context("a", 2, 2, 2, "parent", "home", True, True, "isoler")
            b = replace(a, agent="b", observed_through=3)

            async def decide(context, allowed):
                return Proposal(Action.STAY_HOME, "test", {})

            provider = SimpleNamespace(decide=decide)
            allowed = (Action.STAY_HOME,)
            result = await scheduler.collect(
                [Request(b, provider, allowed, 1), Request(a, provider, allowed, 1)],
                lambda agent: replace(a, agent=agent),
            )
            self.assertEqual(list(result), ["a"])
            self.assertEqual([r["agent"] for r in scheduler.journal], ["a", "b"])
            self.assertEqual(scheduler.counters["temporal_violation_detected"], 1)

        asyncio.run(run())

    def test_async_keeps_running_and_discards_late_or_silent_agent(self):
        async def run():
            scheduler = Scheduler("async")
            release = asyncio.Event()
            a = Context("a", 2, 2, 2, "parent", "home", True, True, "isoler")
            b = replace(a, agent="b")

            async def decide(context, allowed):
                if context.agent == "a":
                    await release.wait()
                    return Proposal(Action.STAY_HOME, "test", {})
                await asyncio.Future()

            provider = SimpleNamespace(decide=decide)
            try:
                requests = [
                    Request(a, provider, (Action.STAY_HOME,), 1),
                    Request(b, provider, (Action.STAY_HOME,), 0.01),
                ]
                self.assertEqual(await scheduler.collect(requests, lambda _: a), {})
                release.set()
                await asyncio.wait(
                    [task for _, task in scheduler.pending.values()], timeout=1
                )
                self.assertEqual(
                    await scheduler.collect(
                        [],
                        lambda agent: replace(a, agent=agent, tick=3, world_version=3),
                    ),
                    {},
                )
                self.assertEqual(scheduler.counters["stale_decision"], 1)
                self.assertEqual(scheduler.counters["timeout"], 1)
            finally:
                await scheduler.close()

        asyncio.run(run())
