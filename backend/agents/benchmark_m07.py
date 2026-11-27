"""Compare les politiques sur les mêmes contextes annotés de Corvale."""

import argparse
import asyncio
import json
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

from .decisions import (
    Action,
    Context,
    Proposal,
    Rules,
    current_actions,
    observed_context,
    resolve,
)
from .openjev_adapter import OpenJEV
from .providers.llamacpp import LlamaCpp


class StructuredBenchmark:
    def __init__(self, model, port, sha256=None):
        self.model = model
        self.sha256 = sha256
        self.provider = LlamaCpp(port)
        self.evidence = {}

    async def decide(self, context, allowed_actions):
        schema = {
            "type": "object",
            "required": ["action"],
            "additionalProperties": False,
            "properties": {"action": {"enum": list(allowed_actions)}},
        }
        data = json.dumps(
            {"context": observed_context(context), "actions": allowed_actions},
            ensure_ascii=False,
        )
        prompt = (
            "<start_of_turn>user\nChoisis une action pour ce personnage fictif. "
            "Réponds avec un objet JSON contenant uniquement action.\n"
            + data
            + "<end_of_turn>\n<start_of_turn>model\n"
        )
        self.evidence = {
            "model": self.model,
            "model_sha256": self.sha256,
            "prompt": prompt,
        }
        result = await self.provider.generate(prompt, schema, timeout=30, max_tokens=32)
        self.evidence.update(asdict(result))
        decoded = json.loads(result.text)
        if not isinstance(decoded, dict) or set(decoded) != {"action"}:
            raise ValueError("Réponse structurée invalide")
        return Proposal(
            Action(decoded["action"]),
            "Choix structuré",
            self.evidence,
        )


async def benchmark(model, gemma=False):
    cases = json.loads(Path("configs/scenarios/decisions_m07.json").read_bytes())
    results = []
    for case in cases:
        profile = case["agent"].split("_")[0]
        context = Context(
            case["agent"],
            88,
            88,
            88,
            profile,
            "domicile",
            True,
            True,
            "isoler" if profile == "parent" else "maintenir",
            (case["stimulus"], "Bulletin du dispensaire disponible"),
            (
                "Un bulletin officiel est arrivé à 81 h.",
                "La boutique doit couvrir ses charges."
                if profile == "commercant"
                else "Le parent peut rester chez lui.",
            ),
        )
        allowed = (
            (Action.FOLLOW_ROUTINE, Action.REDUCE_CONTACTS)
            if profile == "commercant"
            else (Action.STAY_HOME, Action.REDUCE_CONTACTS)
        )
        providers = {"rules": Rules()}
        if gemma:
            providers["gemma"] = StructuredBenchmark(
                "gemma3:4b" if profile == "parent" else "gemma3:1b",
                18892 if profile == "parent" else 18891,
            )
        if model:
            providers["openjev"] = OpenJEV(model)
        for name, provider in providers.items():
            start = perf_counter()
            proposal, status = await resolve(provider, context, allowed, context)
            results.append(
                {
                    "provider": name,
                    "expected": case["expected"],
                    "context": {
                        k: v for k, v in asdict(context).items() if k != "available"
                    },
                    "allowed": [a for a in allowed if a in current_actions(context)],
                    "status": status,
                    "selected": proposal.action,
                    "evidence": proposal.evidence,
                    "matches": status == "accepted"
                    and proposal.action == case["expected"],
                    "elapsed_ms": (perf_counter() - start) * 1000,
                }
            )
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--openjev-model", help="Identifiant exact du service local sur le port 8791"
    )
    parser.add_argument(
        "--gemma", action="store_true", help="Utiliser les deux serveurs locaux M06"
    )
    args = parser.parse_args()
    print(
        json.dumps(
            asyncio.run(benchmark(args.openjev_model, args.gemma)),
            ensure_ascii=True,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
