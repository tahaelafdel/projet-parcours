import asyncio
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient

from backend.agents.decisions import Action, Proposal
from backend.agents.scheduler import Request, Scheduler
from backend.api.app import decision_context, make_app
from backend.api.session import Live
from backend.config import load_run
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario


class IncidentsM13(unittest.TestCase):
    def test_silent_agent_does_not_block_world_and_counter_is_visible(self):
        async def exercise(directory):
            config = Path("configs/runs/baseline.yaml")
            sim = Baseline(
                Scenario(load_run(config), Path("configs/scenarios/corvale_map.yaml"))
            )
            live = Live(sim, None, directory / "live.sqlite3")
            scheduler = Scheduler("async")
            sim.clock.tick = 8
            healthy = "parent_quartier_haut_01"
            blocked = "commercant_quartier_bas_01"

            async def decide(context, allowed):
                if context.agent == blocked:
                    await asyncio.Future()
                return Proposal(Action.STAY_HOME, "réponse valide", {})

            provider = SimpleNamespace(decide=decide)
            try:
                requests = [
                    Request(
                        decision_context(live, agent),
                        provider,
                        (Action.STAY_HOME,),
                        0.02 if agent == blocked else 1,
                    )
                    for agent in (healthy, blocked)
                ]
                self.assertEqual(
                    await scheduler.collect(
                        requests, lambda a: decision_context(live, a)
                    ),
                    {},
                )
                await asyncio.sleep(0.05)
                proposals = await scheduler.collect(
                    [], lambda a: decision_context(live, a)
                )
                self.assertEqual(set(proposals), {healthy})
                live.update(advance=True, overrides=proposals)
                self.assertEqual(live.frame["tick"], 9)
                self.assertEqual(live.frame["agents"][healthy]["action"], "isoler")
                self.assertEqual(scheduler.counters["timeout"], 1)
                self.assertEqual(scheduler.counters["discarded"], 1)
                app = make_app(config, memory_db=directory / "api.sqlite3")
                with TestClient(app) as client:
                    app.state.scheduler = scheduler
                    response = client.get("/causality")
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.json()["counters"]["timeout"], 1)
                    self.assertEqual(response.json()["counters"]["discarded"], 1)
            finally:
                await scheduler.close()
                live.repo.close()

        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            asyncio.run(exercise(Path(tmp)))
