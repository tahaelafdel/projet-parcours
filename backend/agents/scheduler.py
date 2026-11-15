"""Ordonnanceur de propositions indépendant de l'horloge murale du moteur."""

import asyncio
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from time import perf_counter

from .decisions import ActionValidator, Context, DecisionProvider


@dataclass(frozen=True)
class Request:
    context: Context
    provider: DecisionProvider
    allowed: tuple
    timeout: float


async def timed_decision(request, timing):
    try:
        return await asyncio.wait_for(
            request.provider.decide(request.context, request.allowed), request.timeout
        )
    finally:
        timing["ended"] = perf_counter()


class Scheduler:
    def __init__(self, mode: str):
        if mode not in ("sync", "async"):
            raise ValueError("Mode inconnu")
        self.mode = mode
        self.pending = {}
        self.timing = {}
        self.counters = Counter(
            dict.fromkeys(
                (
                    "temporal_violation_detected",
                    "stale_decision",
                    "replan",
                    "timeout",
                    "discarded",
                ),
                0,
            )
        )
        self.journal = []

    async def collect(self, requests, current):
        for request in requests:
            agent = request.context.agent
            if agent not in self.pending:
                timing = {"started": perf_counter()}
                task = asyncio.create_task(timed_decision(request, timing))
                self.pending[agent] = request, task
                self.timing[agent] = timing
        if self.mode == "sync" and self.pending:
            await asyncio.wait([entry[1] for entry in self.pending.values()])
        accepted = {}
        for agent in sorted(self.pending):
            request, task = self.pending[agent]
            if not task.done():
                continue
            del self.pending[agent]
            timing = self.timing.pop(agent)
            context = request.context
            now = current(agent)
            row = {
                "agent": agent,
                "simulated_at": context.tick,
                "observed_through": context.observed_through,
                "world_version": context.world_version,
                "effective_at": None,
                "elapsed_ms": (timing["ended"] - timing["started"]) * 1000,
            }
            try:
                proposal = task.result()
                row["action"] = proposal.action
                row["evidence"] = proposal.evidence
                if (
                    context.observed_through > context.tick
                    or context.observed_through > now.tick
                ):
                    row["status"] = "temporal_violation_detected"
                elif (
                    context.tick != now.tick
                    or context.world_version != now.world_version
                ):
                    row["status"] = "stale_decision"
                else:
                    ActionValidator().validate(proposal, context, request.allowed, now)
                    accepted[agent] = (proposal, context, request.allowed)
                    row.update(status="accepted", effective_at=now.tick)
            except TimeoutError:
                row["status"] = "timeout"
            except (OSError, ValueError, TypeError, KeyError) as error:
                row.update(status="invalid", error=str(error))
            evidence = getattr(request.provider, "evidence", None)
            if evidence and "evidence" not in row:
                row["evidence"] = evidence.copy()
            self.counters[row["status"]] += 1
            if row["status"] != "accepted":
                self.counters["discarded"] += 1
            row["processed_at"] = datetime.now(UTC).isoformat()
            self.journal.append(row)
        return accepted

    async def close(self):
        tasks = [entry[1] for entry in self.pending.values()]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self.counters["discarded"] += len(tasks)
        self.pending.clear()
        self.timing.clear()
