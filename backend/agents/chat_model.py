"""Décision structurée par un modèle génératif servi par llama.cpp.

Le gabarit de conversation propre à chaque modèle est appliqué par le serveur
(`/apply-template`), puis la génération est contrainte par un schéma JSON qui
n'autorise que les actions permises. Le moteur valide ensuite l'action.
"""

import asyncio
import json
from dataclasses import asdict
from urllib.request import ProxyHandler, Request, build_opener

from .decisions import Action, Proposal, observed_context
from .providers.llamacpp import LlamaCpp

INSTRUCTIONS = (
    "Tu décides de l'action d'un habitant fictif de la ville de Corvale pendant "
    "une épidémie. Utilise seulement le contexte fourni. Réponds avec un objet "
    "JSON contenant uniquement la clé action."
)


class ChatDecision:
    def __init__(self, model: str, port: int, sha256: str | None = None):
        self.model = model
        self.port = port
        self.sha256 = sha256
        self.provider = LlamaCpp(port)
        self.evidence = {}

    def _template(self, messages, timeout):
        request = Request(
            f"http://127.0.0.1:{self.port}/apply-template",
            json.dumps(
                {
                    "messages": messages,
                    "chat_template_kwargs": {"enable_thinking": False},
                }
            ).encode(),
            {"Content-Type": "application/json"},
        )
        with build_opener(ProxyHandler({})).open(request, timeout=timeout) as reply:
            return json.load(reply)["prompt"]

    async def decide(self, context, allowed_actions):
        schema = {
            "type": "object",
            "required": ["action"],
            "additionalProperties": False,
            "properties": {"action": {"enum": list(allowed_actions)}},
        }
        data = json.dumps(
            {"contexte": observed_context(context), "actions": list(allowed_actions)},
            ensure_ascii=False,
        )
        messages = [
            {"role": "system", "content": INSTRUCTIONS},
            {"role": "user", "content": data},
        ]
        prompt = await asyncio.to_thread(self._template, messages, 10)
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
            Action(decoded["action"]), "Choix du modèle " + self.model, self.evidence
        )
