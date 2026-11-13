import asyncio
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import AsyncMock

from backend.agents.decisions import (
    Action,
    Context,
    Proposal,
    current_actions,
    resolve,
    world_context,
)
from backend.agents.openjev_adapter import decode
from backend.config import load_run
from backend.simulation.baseline import Baseline, decision_reason
from backend.simulation.world import Scenario


class M07(unittest.TestCase):
    def test_scores_and_fallback(self):
        context = Context(
            "a", 8, 8, 8, "commercant", "domicile", False, False, "maintenir"
        )
        allowed = (Action.FOLLOW_ROUTINE, Action.STAY_HOME)
        answer = {
            "answers": {
                "action": {
                    "type": "choice",
                    "choice": "STAY_HOME",
                    "probabilities": {"STAY_HOME": 0.75, "FOLLOW_ROUTINE": 0.25},
                }
            }
        }
        proposal = decode(answer, allowed)
        self.assertEqual(proposal.action, Action.STAY_HOME)
        answer["answers"]["action"]["probabilities"]["STAY_HOME"] = float("nan")
        with self.assertRaises(ValueError):
            decode(answer, allowed)
        provider = AsyncMock()
        provider.decide.side_effect = TimeoutError("service absent")
        result, verdict = asyncio.run(resolve(provider, context, allowed, context))
        self.assertEqual((result.action, verdict), (Action.FOLLOW_ROUTINE, "fallback"))
        self.assertEqual(provider.decide.await_count, 1)

    def test_invalid_override_cannot_change_world(self):
        for case in ("future", "stale", "permission", "closed"):
            with self.subTest(case=case):
                sim = Baseline(
                    Scenario(
                        load_run(Path("configs/runs/baseline.yaml")),
                        Path("configs/scenarios/corvale_map.yaml"),
                    )
                )
                sim.clock.tick = 8
                r = sim.world.residents["commercant_quartier_bas_01"]
                sim.market_closed = case == "closed"
                current = world_context(sim, r, "maintenir")
                action = Action.OPEN_SHOP if case == "closed" else Action.STAY_HOME
                context = (
                    replace(current, observed_through=9)
                    if case == "future"
                    else (
                        replace(current, world_version=7)
                        if case == "stale"
                        else current
                    )
                )
                allowed = (
                    (Action.FOLLOW_ROUTINE,)
                    if case == "permission"
                    else (*current_actions(current), action)
                )
                verdicts = []
                list(
                    sim.step(
                        overrides={
                            r.id: (Proposal(action, "test", {}), context, allowed)
                        },
                        on_validation=verdicts.append,
                    )
                )
                self.assertEqual(r.action, decision_reason(r)[0])
                self.assertEqual(verdicts[0]["status"], "fallback")
