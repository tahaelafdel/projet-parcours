import json
from collections import Counter, deque
from dataclasses import asdict
from pathlib import Path
from typing import TextIO
from uuid import uuid4

from ..agents.language import interpret, role_exit
from ..simulation.baseline import Baseline, Event
from ..memory.repository import MemoryRepository, embedder
from ..memory.session import ResidentMemory
from ..graphs import Indicators
from ..replay import Journal, read_journal


CLAIMS = ("contact_rapproche", "puits")


class Live:
    def __init__(
        self,
        sim: Baseline,
        recording: TextIO | None,
        database: Path,
        journal: Journal | None = None,
    ):
        self.sim = sim
        self.recording = recording
        self.journal = journal
        self.archive_events = []
        self.id = str(uuid4())
        self.revision = 0
        self.paused = True
        self.speed = 1
        self.end = sim.data["clock"]["days"] * 24
        self.allowed = sim.data.get("interactive_actions", []) if not sim.sir else []
        self.decisions = {}
        self.accepted = set()
        self.assigned = {}
        self.claims = {}
        self.bridge = None
        self.step_events = []
        self.inbox = {}
        self.written = {}
        self.language = Counter()
        self.repo = MemoryRepository(database, self.id)
        self.memories = ResidentMemory(self.repo, sim)
        self.indicators = Indicators(self.repo.db, self.id)
        self.activity = deque(maxlen=12)
        self.curve = []
        self.pending = set()
        # Dossiers de preuve des décisions de modèles (results/parties/…).
        self.evidence_path = None
        self.map = {
            "locations": {k: [v.x, v.y] for k, v in sim.world.locations.items()},
            "links": [
                [a, b]
                for a, neighbors in sorted(sim.world.links.items())
                for b in sorted(neighbors)
                if a < b
            ],
            "public": list(sim.data["places"]),
        }
        self.frame = self.capture([])
        if journal:
            journal.append(packet(self.frame), self.frame)

    def capture(self, pulses):
        sim = self.sim
        residents = {}
        for key, r in sim.world.residents.items():
            residents[key] = asdict(r) | {
                "provider": self.assigned.get(key, "rules"),
                "decision": self.decisions.get(key),
                "memories": self.memories.inspect(key, sim.clock.tick),
            }
            if sim.extended:
                status = sim.status(key)
                residents[key]["etendu"] = {
                    "masque": sim.masked(key),
                    "test": status["resultat"],
                    "positif_connu": sim.known_positive(key),
                }
        point = sim.curve_point()
        point.update(
            self.indicators.point(
                sim.clock.tick,
                residents,
                sim.data["beliefs"]["cause_truth"],
                point["I"],
            )
        )
        if self.curve and self.curve[-1]["tick"] == point["tick"]:
            self.curve[-1] = point
        else:
            self.curve.append(point)
        if self.bridge and self.bridge.last_tick != sim.clock.tick:
            # Les événements du pas et son indicateur partent vers Kafka.
            self.bridge.save(self.step_events, sim.clock.tick, point, self.assigned)
            self.step_events = []
        frame = {
            "session": self.id,
            "revision": self.revision,
            "tick": sim.clock.tick,
            "mode": "live",
            "paused": self.paused,
            "speed": self.speed,
            "finished": sim.clock.tick >= self.end,
            "market_closed": sim.market_closed,
            **({"kafka": self.bridge.snapshot()} if self.bridge else {}),
            # Absent d'une partie à règles sans option : les trames restent
            # identiques aux archives de rejeu existantes.
            **(
                {
                    "systems": {
                        "kafka": bool(self.bridge),
                        "memoire": getattr(embedder(), "version", None) or "lexicale",
                        "decideurs": sorted(set(self.assigned.values())),
                    }
                }
                if self.bridge or self.assigned or embedder()
                else {}
            ),
            "map": self.map,
            "agents": residents,
            "curve": list(self.curve),
            "pulses": pulses,
            "activity": list(self.activity),
            "allowed": self.allowed,
        }
        if sim.extended:
            hour = sim.clock.tick % 24
            frame["etendu"] = {
                "stock_masques": sim.mask_stock,
                "distribution": sim.distribution_until > sim.clock.tick,
                "campagne": sim.campaign_until > sim.clock.tick,
                "ouverts": sorted(
                    place
                    for place in sim.data["places"]
                    if sim.open_at(place, hour * 60)
                ),
            }
        if self.recording:
            self.recording.write(json.dumps(frame, ensure_ascii=False) + "\n")
            self.recording.flush()
        return frame

    def update(self, advance=False, overrides=None, inference=()):
        sim = self.sim
        pulses = []
        if advance:
            for action in sorted(self.pending):
                if action in ("distribuer_masques", "campagne_depistage"):
                    if action == "distribuer_masques":
                        sim.distribute_masks()
                    else:
                        sim.testing_campaign()
                    self.activity.appendleft(
                        {"kind": "command", "source": action, "tick": sim.clock.tick}
                    )
                    if self.journal:
                        self.archive_events.append(self.activity[0].copy())
                    continue
                if action == "fermer_marche":
                    sim.market_closed = True
                    self.activity.appendleft(
                        {"kind": "command", "source": action, "tick": sim.clock.tick}
                    )
                    if self.journal:
                        self.archive_events.append(self.activity[0].copy())
                    continue
                entry = {
                    "id": f"{action}_manuel_{sim.clock.tick}",
                    "claim": "puits" if action == "rumeur" else "contact_rapproche",
                    "audience": "sceptique" if action == "rumeur" else "ville",
                }
                self.observe(sim.broadcast(entry), pulses)
            self.pending.clear()
            reasons = {}
            self.accepted = set()

            def validated(verdict):
                if verdict["status"] == "accepted":
                    self.accepted.add(verdict["agent"])
                if self.journal:
                    self.archive_events.append(verdict | {"kind": "validation"})

            self.observe(
                sim.step(
                    reasons.__setitem__,
                    self.memories.recall,
                    overrides=overrides,
                    on_validation=validated,
                ),
                pulses,
                reasons,
            )
            if overrides:
                self.apply_choices(overrides, pulses)
            self.memories.summarize(sim.clock.tick)
        self.revision += 1
        previous = self.frame
        self.frame = self.capture(pulses)
        if self.journal and not previous["finished"]:
            self.journal.append(
                packet(self.frame, previous), self.frame, self.archive_events, inference
            )
            self.archive_events.clear()

    # --- Autonomie des habitants confiés à un modèle -------------------------

    def choices_for(self, agent, tick):
        """Valeurs permises pour les choix d'un habitant, d'après ce qu'il sait."""
        sim = self.sim
        resident = sim.world.residents[agent]
        known = {
            claim
            for claim, (_, received) in self.claims.get(agent, {}).items()
            if received <= tick
        }
        beliefs = sorted(known | {resident.beliefs["cause_presumee"]})
        near = sorted(sim.world.social.get(agent, set()))
        here = sorted(
            r.id
            for r in sim.world.residents.values()
            if r.location == resident.location and r.id != agent
        )
        people = list(dict.fromkeys(near + here))[:8]
        hour = tick % 24
        places = sorted(
            place
            for place, data in sim.data["places"].items()
            if data["open_hours"][0] <= hour < data["open_hours"][1]
            and not (place == "marche" and sim.market_closed)
        )
        return (
            ("croyance", tuple(beliefs)),
            ("prevenir", ("personne", *people)),
            ("aller", ("nulle_part", *places)),
        )

    def last_decision(self, agent):
        decision = self.decisions.get(agent)
        if not decision or agent not in self.assigned:
            return ()
        text = f"Ma dernière décision ({decision['tick']} h) : {decision['action']}."
        if decision.get("reason"):
            text += " " + decision["reason"]
        return (text,)

    def dossier(self, agent, proposal, context):
        """Preuve d'une décision de modèle : texte rédigé, souvenirs, scores, verdict."""
        evidence = proposal.evidence or {}
        redaction = evidence.get("redaction") or {}
        written = redaction.get("choix") if isinstance(redaction, dict) else None
        return {
            "modele": evidence.get("redacteur") or evidence.get("model"),
            "decideur": evidence.get("decideur", evidence.get("model")),
            "texte": written or evidence.get("choix") or {},
            "action_proposee": evidence.get("action_proposee_par_le_redacteur"),
            "accord": evidence.get("accord_redacteur"),
            "souvenirs": list(context.memories),
            "faits": list(context.facts),
            "scores": evidence.get("scores") or {},
            "action": str(proposal.action),
            "verdict": "accepte" if agent in self.accepted else "repli",
            "latences": evidence.get("latences") or {},
        }

    def write_evidence(self, agent, tick, dossier):
        if self.evidence_path is None:
            return
        self.evidence_path.parent.mkdir(parents=True, exist_ok=True)
        with self.evidence_path.open("a", encoding="utf-8") as stream:
            stream.write(
                json.dumps({"tick": tick, "agent": agent} | dossier, ensure_ascii=False)
                + "\n"
            )

    def extended_facts(self, agent):
        """Ce que l'habitant sait de son test et de son masque (scénario étendu)."""
        sim = self.sim
        if not sim.extended:
            return ()
        status = sim.status(agent)
        facts = []
        if status["resultat"]:
            facts.append(
                f"Mon dernier test ({status['teste']} h) est {status['resultat']}."
            )
        if sim.masked(agent):
            facts.append(f"Je porte un masque jusqu'à {status['masque_jusqu']} h.")
        return tuple(facts)

    def received_messages(self, agent, tick):
        """Messages en langage naturel reçus depuis 24 h, tels qu'ils ont été écrits."""
        return tuple(
            f"Message de {sender.replace('_', ' ')} à {sent} h : « {text} »"
            for sent, sender, text in list(self.inbox.get(agent, ()))[-3:]
            if tick - 24 <= sent <= tick
        )

    def apply_choices(self, overrides, pulses):
        """Valide puis applique croyance, alerte et lieu choisis par un modèle."""
        sim = self.sim
        if sim.goals is None:
            sim.goals = {}
        for agent in sorted(self.accepted):
            if agent not in overrides:
                continue
            proposal, context, _ = overrides[agent]
            # Sans choix (OpenJEV), la décision est seulement mémorisée.
            choice = (proposal.evidence or {}).get("choix") or {}
            tick = context.tick
            allowed = dict(self.choices_for(agent, tick))
            resident = sim.world.residents[agent]
            applied = {}
            if context.memories:
                # Souvenirs retrouvés par la recherche mémoire (RAG) pour cette décision.
                applied["souvenirs_consultes"] = list(context.memories)
            belief = choice.get("croyance")
            if (
                belief in allowed["croyance"]
                and belief != resident.beliefs["cause_presumee"]
            ):
                source = self.claims.get(agent, {}).get(belief, ("reflexion", tick))[0]
                resident.beliefs["cause_presumee"] = belief
                self.observe(
                    [
                        Event(
                            tick,
                            "belief",
                            agent,
                            {
                                "source": source,
                                "changes": {"cause_presumee": belief},
                                "trust": resident.trust,
                                "cause_accurate": belief
                                == sim.data["beliefs"]["cause_truth"],
                                "origin": "modele",
                            },
                        )
                    ],
                    pulses,
                )
                applied["croyance"] = belief
            elif belief not in allowed["croyance"] and belief is not None:
                applied["croyance_refusee"] = belief
            reason = str(choice.get("raison", proposal.reason))
            if choice:
                self.language["role_checked"] += 1
                exit_reason = role_exit(reason)
                if exit_reason:
                    self.language["role_exits"] += 1
                    applied["sortie_de_role"] = exit_reason
            target = choice.get("prevenir")
            claim = resident.beliefs["cause_presumee"]
            text = str(choice.get("message", "")).strip()[:200]
            if target in allowed["prevenir"] and target != "personne":
                if "message" in choice:
                    # Message rédigé : le moteur lit le texte, pas l'intention.
                    self.language["role_checked"] += 1
                    exit_reason = role_exit(text)
                    if exit_reason or not text:
                        if exit_reason:
                            self.language["role_exits"] += 1
                            applied["sortie_de_role"] = exit_reason
                        applied["message_refuse"] = text or "(vide)"
                    else:
                        carried = interpret(text)
                        self.language["messages_written"] += 1
                        self.language[
                            "messages_vague"
                            if carried is None
                            else "messages_faithful"
                            if carried == claim
                            else "messages_distorted"
                        ] += 1
                        self.written[f"alerte:{agent}:{tick}"] = (
                            carried,
                            claim,
                            text,
                            target,
                        )
                        self.observe(
                            sim.warn(agent, target, carried, tick, text), pulses
                        )
                        applied["prevenu"] = target
                        applied["message"] = text
                        applied["cause_transmise"] = carried or "aucune"
                elif claim in CLAIMS:
                    self.observe(sim.warn(agent, target, claim, tick), pulses)
                    applied["prevenu"] = target
                else:
                    applied["prevenu_refuse"] = target
            place = choice.get("aller")
            if place in allowed["aller"] and place != "nulle_part":
                if resident.action in ("isoler", "dispensaire"):
                    applied["lieu_refuse"] = place
                else:
                    hours = sim.data["clock"]["decision_hours"]
                    later = [h for h in hours if h > tick % 24]
                    until = tick - tick % 24 + (later[0] if later else 24 + hours[0])
                    sim.goals[agent] = (place, until)
                    applied["lieu"] = place
            self.repo.add(
                owner=agent,
                layer="episode",
                event=f"decision:{tick}:{agent}",
                source="moi",
                created=tick,
                available=tick,
                received=tick,
                title=f"Ma décision de {tick % 24} h",
                text=f"J'ai choisi {resident.action}. {reason}".strip(),
                reliability=1.0,
            )
            if agent in self.decisions:
                self.decisions[agent] = self.decisions[agent] | {
                    "choix": applied,
                    "preuve": self.dossier(agent, proposal, context),
                }
                self.write_evidence(agent, tick, self.decisions[agent]["preuve"])

    def observe(self, events, pulses, reasons=None):
        for event in events:
            key = event.agent_id
            item = {
                "kind": event.kind,
                "tick": event.tick,
                "agent": key,
                **event.payload,
            }
            if event.kind == "contact" and len(pulses) < 160:
                residents = self.sim.world.residents
                other = event.payload["with"]
                if {residents[key].state, residents[other].state} == {"I", "S"}:
                    pulses.append({"kind": "contact", "agent": key, "other": other})
            if event.kind == "decision":
                previous = self.decisions.get(key, {}).get("action", "maintenir")
                item["previous_action"] = previous
                if reasons[key].startswith("Contacts rapprochés retenus"):
                    item["rule_source"] = "belief"
                accepted = key in self.accepted
                item["decided_by"] = "model" if accepted else "rules"
                # Lien causal côté moteur : la croyance du bulletin est tenue
                # au moment de la décision, quel que soit l'auteur du texte.
                resident = self.sim.world.residents[key]
                if (
                    accepted
                    and resident.beliefs["cause_presumee"] == "contact_rapproche"
                ):
                    item["rule_source"] = "belief"
                event = type(event)(event.tick, event.kind, key, item)
                # Les trames restent identiques aux archives antérieures.
                shown = {k: v for k, v in item.items() if k != "decided_by"}
                self.decisions[key] = shown | {"reason": reasons[key]}
            elif event.kind in {"test", "masque"}:
                pulses.append({"kind": event.kind, "agent": key})
                if event.kind == "test":
                    result = event.payload["result"]
                    title = f"Mon test de dépistage ({event.tick % 24} h)"
                    text = f"Mon test de dépistage est {result}."
                else:
                    title = "Mon masque"
                    text = (
                        "J'ai acheté un masque à la pharmacie."
                        if event.payload["source"] == "achat"
                        else "J'ai reçu un masque gratuit au marché."
                    )
                self.repo.add(
                    owner=key,
                    layer="episode",
                    event=f"{event.kind}:{event.tick}:{key}",
                    source="moi",
                    created=event.tick,
                    available=event.tick,
                    received=event.tick,
                    title=title,
                    text=text,
                    reliability=1.0,
                )
                self.activity.appendleft(item)
            elif event.kind in {"message", "belief", "exposure"}:
                pulses.append({"kind": event.kind, "agent": key})
                if event.kind == "message" and event.payload.get("claim") in CLAIMS:
                    self.claims.setdefault(key, {})[event.payload["claim"]] = (
                        event.payload["source"],
                        event.tick,
                    )
                if event.kind == "message" and event.payload.get("text"):
                    self.inbox.setdefault(key, deque(maxlen=6)).append(
                        (
                            event.tick,
                            event.payload.get("sender", ""),
                            event.payload["text"],
                        )
                    )
                if (
                    event.kind == "belief"
                    and event.payload.get("source") in self.written
                    and "cause_presumee" in event.payload.get("changes", {})
                ):
                    # Changement de croyance qui suit un message rédigé par un modèle.
                    self.language["beliefs_after_written"] += 1
                if event.kind == "message":
                    item["source_event_id"] = self.memories.receive(event)
                    sender = event.payload.get("sender")
                    if sender in self.sim.world.residents:
                        pulses.append({"kind": "relay", "agent": sender, "other": key})
                self.activity.appendleft(item)
            self.indicators.record(event, self.sim.world.residents.get(key))
            if self.bridge:
                self.step_events.append(event)
            if self.journal:
                self.archive_events.append(
                    item
                    | ({"reason": reasons[key]} if event.kind == "decision" else {})
                )

    def command(self, name: str, value: int | None):
        if name in {
            "bulletin",
            "rumeur",
            "fermer_marche",
            "distribuer_masques",
            "campagne_depistage",
        }:
            if name not in self.allowed or self.frame["finished"]:
                raise ValueError("Action indisponible dans ce scénario")
            if name == "fermer_marche" and self.sim.market_closed:
                raise ValueError("Le marché est déjà fermé")
            self.pending.add(name)
        elif name == "pause":
            self.paused = not self.paused
            self.update()
        elif name == "speed" and value in (1, 2, 4):
            self.speed = value
            self.update()
        else:
            raise ValueError("Commande inconnue ou vitesse invalide")


class Replay:
    def __init__(self, path: Path):
        self.path = path
        with path.open(encoding="utf-8") as stream:
            self.frames = read_journal(json.loads(line) for line in stream)
        if not self.frames:
            raise ValueError("Enregistrement vide")
        self.index = 0
        self.revision = 0
        self.paused = True
        self.speed = 1

    @property
    def frame(self):
        return self.frames[self.index] | {
            "revision": self.revision,
            "mode": "replay",
            "paused": self.paused,
            "speed": self.speed,
            "allowed": [],
            "finished": self.index == len(self.frames) - 1,
        }

    def update(self, advance=False):
        if advance:
            self.index += 1
        self.revision += 1

    def command(self, name: str, value: int | None):
        if name == "pause":
            self.paused = not self.paused
        elif name == "speed" and value in (1, 2, 4):
            self.speed = value
        else:
            raise ValueError("Commandes de scénario indisponibles en lecture")
        self.update()


def packet(current, previous=None):
    if previous is None:
        return {"type": "snapshot", **current}
    return {
        "type": "delta",
        "base_revision": previous["revision"],
        **{k: v for k, v in current.items() if k not in {"map", "agents", "curve"}},
        "agents": {
            k: v for k, v in current["agents"].items() if previous["agents"].get(k) != v
        },
        "curve_from": max(0, len(previous["curve"]) - 1),
        "curve": current["curve"][max(0, len(previous["curve"]) - 1) :],
    }
