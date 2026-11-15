"""Allocation et vagues synchrones de la campagne M12."""

import asyncio
from collections import Counter
from dataclasses import replace

from backend.agents.benchmark_m07 import StructuredBenchmark
from backend.agents.decisions import ROUTINE, world_context
from backend.agents.scheduler import Request
from backend.api.app import decision_context
from backend.simulation.baseline import decision_reason


def allocate(residents, profiles):
    allocation = {}
    for profile in profiles:
        group = sorted(
            (
                resident
                for resident in residents.values()
                if resident.profile == profile["id"]
            ),
            key=lambda resident: (
                int(resident.id.rsplit("_", 1)[1]),
                resident.district
                != (
                    "quartier_haut"
                    if int(resident.id.rsplit("_", 1)[1]) % 2
                    else "quartier_bas"
                ),
            ),
        )
        sizes = [
            size for size in ("large", "small", "rule") for _ in range(profile[size])
        ]
        allocation.update(
            (resident.id, size) for resident, size in zip(group, sizes, strict=True)
        )
    if set(allocation) != set(residents) or Counter(allocation.values()) != {
        "large": 6,
        "small": 12,
        "rule": 42,
    }:
        raise ValueError("Allocation hybride M00 invalide")
    return allocation


async def wave(live, schedulers, models, allocation, *, retrieval=True, openjev=None):
    def context_for(agent):
        tick = live.sim.clock.tick
        observations = [
            row["text"]
            for row in live.repo.visible(agent, tick, ("episode",))
            if row["received_sim_at"] >= max(0, tick - 1)
        ][:5]
        if retrieval:
            context = decision_context(live, agent)
        else:
            resident = live.sim.world.residents[agent]
            context = world_context(live.sim, resident, decision_reason(resident)[0])
        return replace(context, facts=tuple(observations))

    async def queue(size):
        scheduler = schedulers[size]
        model = models[size]
        accepted = {}
        for agent, assigned in sorted(allocation.items()):
            if assigned != size:
                continue
            context = context_for(agent)
            request = Request(
                context,
                openjev
                or StructuredBenchmark(model["model"], model["port"], model["sha256"]),
                tuple(ROUTINE.values()),
                8,
            )
            accepted.update(await scheduler.collect([request], context_for))
        return accepted

    small, large = await asyncio.gather(queue("small"), queue("large"))
    return small | large
