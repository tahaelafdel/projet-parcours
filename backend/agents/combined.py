"""OpenJEV décide de l'action ; un modèle local s'occupe du reste.

Pour chaque habitant, le modèle génératif local lit le contexte et écrit sa
raison, la cause qu'il croit vraie, la personne qu'il prévient avec son message
et le lieu où il va. OpenJEV reçoit ensuite le même contexte, enrichi de ce
raisonnement, et choisit seul l'action parmi celles qui sont permises.
"""

from dataclasses import replace

from .decisions import Proposal
from .openjev_adapter import LABELS


class CombinedDecision:
    def __init__(self, openjev, writer):
        self.openjev = openjev
        self.writer = writer
        self.model = f"openjev+{writer.model}"
        self.evidence = {}

    async def decide(self, context, allowed_actions):
        written = None
        try:
            written = await self.writer.decide(context, allowed_actions)
        except (OSError, ValueError, KeyError, TimeoutError) as error:
            # Sans texte du modèle local, OpenJEV décide quand même l'action.
            self.evidence = {"redaction": f"échec : {error}"}
        choix = dict(written.evidence.get("choix", {})) if written else {}
        facts = context.facts
        if choix.get("raison"):
            facts = (*facts, "Mon raisonnement : " + str(choix["raison"]))
        if choix.get("croyance"):
            facts = (*facts, "Cause que je crois vraie : " + str(choix["croyance"]))
        if written and written.action in allowed_actions:
            label = LABELS.get(written.action, str(written.action))
            facts = (*facts, "Ce que j'envisage de faire : " + label)
        # OpenJEV ne répond qu'à la question de l'action (pas de choix annexes).
        decision = await self.openjev.decide(
            replace(context, facts=facts, choices=()), allowed_actions
        )
        evidence = dict(decision.evidence)
        evidence.update(
            decideur="openjev",
            redacteur=self.writer.model,
            action_proposee_par_le_redacteur=str(written.action) if written else None,
            accord_redacteur=bool(written) and written.action == decision.action,
            redaction=written.evidence if written else self.evidence.get("redaction"),
            latences={
                "redaction_ms": (written.evidence or {}).get("latency_ms")
                if written
                else None,
                "decision_ms": decision.evidence.get("latency_ms"),
            },
        )
        if choix:
            evidence["choix"] = choix
        reason = choix.get("raison") or decision.reason
        self.evidence = evidence
        return Proposal(decision.action, reason, evidence)
