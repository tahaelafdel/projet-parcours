"""Contrats entre la simulation et ses services."""

from collections.abc import Mapping, Sequence
from typing import Protocol


class LLMProvider(Protocol):
    def generate(self, *, model: str, prompt: str, max_tokens: int) -> str: ...


class DecisionProvider(Protocol):
    def decide(self, observation: Mapping[str, object]) -> str: ...


class MemoryRepository(Protocol):
    def retrieve(
        self, agent_id: str, query: str, *, through_tick: int
    ) -> Sequence[str]: ...


class EventBus(Protocol):
    def publish(self, event: Mapping[str, object]) -> None: ...


class Clock(Protocol):
    @property
    def tick(self) -> int: ...

    def advance(self) -> None: ...
