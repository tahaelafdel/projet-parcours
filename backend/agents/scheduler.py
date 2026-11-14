"""Ordonnanceur de propositions indépendant de l'horloge murale du moteur."""

import asyncio
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime

from .decisions import ActionValidator, Context, DecisionProvider


@dataclass(frozen=True)
class Request:
    context: Context
    provider: DecisionProvider
    allowed: tuple
    timeout: float


class Scheduler:
    def __init__(self, mode: str):
        if mode not in ("sync", "async"):
            raise ValueError("Mode inconnu")
        self.mode = mode
        self.pending = {}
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
                task = asyncio.create_task(
                    asyncio.wait_for(
                        request.provider.decide(request.context, request.allowed),
                        request.timeout,
                    )
                )
                self.pending[agent] = request, task
        if self.mode == "sync" and self.pending:
            await asyncio.wait([task for _, task in self.pending.values()])
        accepted = {}
        for agent in sorted(self.pending):
            request, task = self.pending[agent]
            if not task.done():
                continue
            del self.pending[agent]
            context = request.context
            now = current(agent)
            row = {
                "agent": agent,
                "simulated_at": context.tick,
                "observed_through": context.observed_through,
                "world_version": context.world_version,
                "effective_at": None,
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
            self.counters[row["status"]] += 1
            if row["status"] != "accepted":
                self.counters["discarded"] += 1
            row["processed_at"] = datetime.now(UTC).isoformat()
            self.journal.append(row)
        return accepted

    async def close(self):
        tasks = [task for _, task in self.pending.values()]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self.counters["discarded"] += len(tasks)
        self.pending.clear()
