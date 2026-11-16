"""Ordonnanceur de propositions indépendant de l'horloge murale du moteur."""

import asyncio
from collections import Counter
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from time import perf_counter

from .decisions import ActionValidator, Context, DecisionProvider


@dataclass(frozen=True)
class Request:
    context: Context
    provider: DecisionProvider
    allowed: tuple
    timeout: float


async def timed_decision(request, timing, gate=None):
    if gate is not None:
        # File d'attente : le délai court à partir du début réel de l'appel.
        await gate.acquire()
        timing["started"] = perf_counter()
    try:
        return await asyncio.wait_for(
            request.provider.decide(request.context, request.allowed), request.timeout
        )
    finally:
        timing["ended"] = perf_counter()
        if gate is not None:
            gate.release()


class Scheduler:
    def __init__(self, mode: str, late: str = "discard", serial: bool = False):
        """`late` : sort d'une réponse arrivée après son pas, en mode asynchrone.
        "discard" l'écarte comme périmée (politique M08) ; "apply" l'applique à
        son arrivée si l'action est encore possible, avec son retard mesuré.
        `serial` : un seul appel à la fois (un serveur de modèle, une file)."""
        if mode not in ("sync", "async") or late not in ("discard", "apply"):
            raise ValueError("Mode inconnu")
        self.mode = mode
        self.late = late
        self.gate = asyncio.Semaphore(1) if serial else None
        self.delays = []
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
                task = asyncio.create_task(timed_decision(request, timing, self.gate))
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
                    if self.late == "apply" and self.mode == "async":
                        # L'information date du pas de la demande ; l'action
                        # s'applique maintenant si elle est encore possible.
                        fresh = replace(now, observed_through=context.observed_through)
                        ActionValidator().validate(
                            proposal, fresh, request.allowed, now
                        )
                        accepted[agent] = (proposal, fresh, request.allowed)
                        delay = now.tick - context.tick
                        self.delays.append(delay)
                        row.update(
                            status="accepted_late",
                            effective_at=now.tick,
                            delay_ticks=delay,
                        )
                    else:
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
            if row["status"] not in ("accepted", "accepted_late"):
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
