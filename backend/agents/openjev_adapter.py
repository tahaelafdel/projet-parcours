import asyncio
import json
from dataclasses import asdict
from math import isclose, isfinite
from time import perf_counter
from urllib.request import ProxyHandler, Request, build_opener

from .decisions import Action, Proposal

LABELS = {
    Action.FOLLOW_ROUTINE: "Suivre sa routine",
    Action.REDUCE_CONTACTS: "Réduire ses contacts",
    Action.STAY_HOME: "Rester au domicile",
    Action.SEEK_CARE: "Aller au dispensaire",
    Action.OPEN_SHOP: "Ouvrir la boutique",
    Action.CLOSE_SHOP: "Fermer la boutique",
    Action.NO_OP: "Conserver l'état",
}


def decode(payload, allowed):
    answer = payload["answers"]["action"]
    scores = answer["probabilities"]
    if answer.get("type") != "choice" or set(scores) != set(allowed):
        raise ValueError("Candidats OpenJEV incompatibles")
    if any(
        type(v) not in (float, int) or not isfinite(v) or not 0 <= v <= 1
        for v in scores.values()
    ):
        raise ValueError("Scores OpenJEV invalides")
    if not isclose(sum(scores.values()), 1, abs_tol=1e-6):
        raise ValueError("Somme des scores OpenJEV invalide")
    choice = min(scores, key=lambda key: (-scores[key], key))
    if answer["choice"] not in scores or scores[answer["choice"]] != scores[choice]:
        raise ValueError("Choix OpenJEV hors maximum")
    return Proposal(
        Action(choice),
        "Maximum du score OpenJEV",
        {
            "scores": scores,
            "selection": "argmax_lexical",
            "usage": payload.get("usage"),
        },
    )


class OpenJEV:
    def __init__(self, model: str, port: int = 8791):
        self.model = model
        self.url = f"http://127.0.0.1:{port}/v1/systemone"

    async def decide(self, context, allowed_actions):
        candidates = {action: LABELS[action] for action in allowed_actions}
        body = {
            "model": self.model,
            "state": asdict(context),
            "questions": {
                "action": {
                    "type": "choice",
                    "criteria": candidates,
                    "instructions": "Choisis l'action la plus cohérente pour cet habitant fictif.",
                }
            },
        }
        raw = json.dumps(body, ensure_ascii=False).encode()
        if len(raw) > 4096:
            raise ValueError("Contexte OpenJEV hors limite locale")

        def run():
            start = perf_counter()
            with build_opener(ProxyHandler({})).open(
                Request(self.url, raw, {"Content-Type": "application/json"}), timeout=25
            ) as response:
                result = decode(json.load(response), candidates)
            result.evidence["latency_ms"] = (perf_counter() - start) * 1000
            return result

        return await asyncio.wait_for(asyncio.to_thread(run), 25)
