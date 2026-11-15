import asyncio
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from backend.agents.demo import Decisions, MAX_TOKENS
from backend.agents.providers.llamacpp import Generation
from backend.simulation.world import Resident


class M06(unittest.TestCase):
    def test_cache_is_exact_and_failure_falls_back(self):
        resident = Resident(
            "a",
            "commercant",
            "haut",
            "a",
            "marche",
            "a",
            {"cause_presumee": "inconnue"},
            0.4,
        )
        provider = SimpleNamespace(
            generate=AsyncMock(
                side_effect=[
                    Generation(
                        '{"action":"reduire","reason":"Prudence","dialogue":"Je vais limiter mes visites."}',
                        80,
                        25,
                        50,
                    ),
                    TimeoutError(),
                    Generation(
                        '{"action":"reduire","reason":"Test","dialogue":"Je suis une IA"}',
                        80,
                        25,
                        50,
                    ),
                ]
            )
        )
        engine = Decisions({"small": provider}, {"small": {"model": "test"}})
        profile = {"size": "small", "allowed": ["maintenir", "reduire"]}

        async def exercise():
            first = await engine.choose(resident, profile, 5, "Bulletin", [])
            self.assertEqual(
                first, await engine.choose(resident, profile, 5, "Bulletin", [])
            )
            self.assertEqual(
                (await engine.choose(resident, profile, 6, "Bulletin", []))[0],
                "maintenir",
            )
            self.assertEqual(
                (await engine.choose(resident, profile, 7, "Bulletin", []))[0],
                "maintenir",
            )
            self.assertEqual(
                (await engine.choose(resident, profile, 8, "Bulletin", []))[0],
                "maintenir",
            )

        asyncio.run(exercise())
        self.assertEqual(provider.generate.await_count, 3)
        prompt = provider.generate.await_args_list[0].args[0]
        payload = json.loads(prompt.split("\n", 2)[2].split("<end_of_turn>", 1)[0])
        self.assertTrue({"state", "since", "severe"}.isdisjoint(payload["resident"]))
        self.assertEqual(
            [e["status"] for e in engine.log],
            ["ok", "ok", "fallback", "fallback", "budget"],
        )
        self.assertTrue(engine.log[1]["cache_hit"])
        self.assertLessEqual(engine.tokens, MAX_TOKENS)
