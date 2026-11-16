import asyncio
import tempfile
import unittest
from pathlib import Path

from backend.agents.decisions import Action, Proposal
from backend.agents.scheduler import Scheduler
from backend.api.app import openjev_step
from backend.api.session import Live
from backend.config import load_run
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario


class Slow:
    def __init__(self, seconds):
        self.seconds = seconds

    async def decide(self, context, allowed):
        await asyncio.sleep(self.seconds)
        return Proposal(Action.STAY_HOME, "Je reste chez moi.", {})


class LateDecisions(unittest.TestCase):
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
        self.agents = ["voisin_quartier_bas_01", "voisin_quartier_bas_02"]
        self.live.assigned = dict.fromkeys(self.agents, "test")
        for _ in range(8):
            self.live.update(advance=True)

    def tearDown(self):
        self.live.repo.close()
        self.folder.cleanup()

    def play(self, late):
        async def scenario():
            scheduler = Scheduler("async", late=late, serial=True)
            provider = Slow(0.05)
            applied = {}
            for _ in range(6):
                accepted = await openjev_step(
                    self.live, scheduler, provider, self.agents, autonomy=False
                )
                self.live.update(advance=True, overrides=accepted)
                for agent in accepted:
                    applied[agent] = self.live.frame["tick"] - 1
                await asyncio.sleep(0.04)
            await scheduler.close()
            return scheduler, applied

        return asyncio.run(scenario())

    def test_late_answers_apply_on_arrival_with_their_delay(self):
        scheduler, applied = self.play("apply")
        self.assertEqual(set(applied), set(self.agents))
        self.assertTrue(all(tick > 8 for tick in applied.values()))
        self.assertTrue(all(delay >= 1 for delay in scheduler.delays))
        for agent in self.agents:
            self.assertEqual(self.live.frame["agents"][agent]["action"], "isoler")
        late = [row for row in scheduler.journal if row["status"] == "accepted_late"]
        self.assertEqual(len(late), 2)
        self.assertTrue(all(row["observed_through"] == 8 for row in late))

    def test_default_policy_still_discards_stale_answers(self):
        scheduler, applied = self.play("discard")
        self.assertEqual(applied, {})
        self.assertEqual(scheduler.counters["stale_decision"], 2)


if __name__ == "__main__":
    unittest.main()
