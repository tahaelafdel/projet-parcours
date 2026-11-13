import asyncio
import json
from dataclasses import dataclass
from time import perf_counter
from typing import Protocol
from urllib.request import ProxyHandler, Request, build_opener


@dataclass(frozen=True)
class Generation:
    text: str
    input_tokens: int
    output_tokens: int
    latency_ms: float


class LLMProvider(Protocol):
    async def generate(
        self, prompt: str, schema: dict, *, timeout: float, max_tokens: int
    ) -> Generation: ...


class LlamaCpp:
    def __init__(self, port: int):
        self.url = f"http://127.0.0.1:{port}"

    async def generate(
        self, prompt: str, schema: dict, *, timeout: float, max_tokens: int
    ) -> Generation:
        def run():
            start = perf_counter()
            client = build_opener(ProxyHandler({}))

            def post(endpoint, body, seconds):
                request = Request(
                    self.url + endpoint,
                    json.dumps(body).encode(),
                    {"Content-Type": "application/json"},
                )
                with client.open(request, timeout=seconds) as response:
                    return json.load(response)

            tokens = post(
                "/tokenize",
                {"content": prompt, "add_special": True, "parse_special": True},
                timeout,
            )["tokens"]
            if len(tokens) > 1024:
                raise ValueError("Contexte supérieur au plafond de 1024 tokens")
            remaining = timeout - (perf_counter() - start)
            if remaining <= 0:
                raise TimeoutError("Budget de temps écoulé")
            result = post(
                "/completion",
                {
                    "prompt": tokens,
                    "json_schema": schema,
                    "temperature": 0,
                    "seed": 4207,
                    "n_predict": max_tokens,
                    "cache_prompt": False,
                },
                remaining,
            )
            return Generation(
                result["content"],
                len(tokens),
                result["timings"]["predicted_n"],
                (perf_counter() - start) * 1000,
            )

        return await asyncio.wait_for(asyncio.to_thread(run), timeout)
