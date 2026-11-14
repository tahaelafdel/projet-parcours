import asyncio
import unittest
from dataclasses import replace
from types import SimpleNamespace

from backend.agents.decisions import Action, Context, Proposal
from backend.agents.scheduler import Request, Scheduler


class M08(unittest.TestCase):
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
