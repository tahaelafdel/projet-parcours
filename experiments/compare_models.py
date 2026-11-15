"""Compare les deux modèles locaux sur les mêmes contextes annotés."""

import asyncio
import csv
import json
from pathlib import Path
from time import perf_counter

from backend.agents.benchmark_m07 import StructuredBenchmark, benchmark
from backend.agents.decisions import Action, Context, resolve
from backend.config import mapping
from backend.api.app import MODEL_CONFIG


async def main():
    settings = mapping(MODEL_CONFIG)
    cases = await benchmark(None)
    rows = []
    for case in cases:
        context = Context(**case["context"])
        allowed = tuple(Action(action) for action in case["allowed"])
        variants = {
            "rules": {
                "action": case["selected"],
                "status": case["status"],
                "duration_ms": case["elapsed_ms"],
                "input_tokens": 0,
                "output_tokens": 0,
            }
        }
        for size in ("small", "large"):
            model = settings[size]
            provider = StructuredBenchmark(
                model["model"], model["port"], model["sha256"]
            )
            started = perf_counter()
            proposal, status = await resolve(provider, context, allowed, context)
            evidence = provider.evidence
            variants[size] = {
                "action": proposal.action,
                "status": status,
                "duration_ms": (perf_counter() - started) * 1000,
                "input_tokens": evidence.get("input_tokens"),
                "output_tokens": evidence.get("output_tokens"),
            }
        assigned = "small" if context.profile == "commercant" else "large"
        variants["hybrid"] = variants[assigned]
        for policy, result in variants.items():
            rows.append(
                {
                    "agent": context.agent,
                    "policy": policy,
                    "model": settings[assigned]["model"]
                    if policy == "hybrid"
                    else settings[policy]["model"]
                    if policy in settings
                    else "rules",
                    "expected": case["expected"],
                    **result,
                    "matches": result["status"] == "accepted"
                    and result["action"] == case["expected"],
                }
            )
    output = Path("results/m13-models")
    output.mkdir(parents=True)
    with (output / "comparison.csv").open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, rows[0])
        writer.writeheader()
        writer.writerows(rows)
    assert len(rows) == 12 and all(row["agent"] for row in rows)
    print(json.dumps(rows, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
