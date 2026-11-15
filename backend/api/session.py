import json
from collections import deque
from dataclasses import asdict
from pathlib import Path
from typing import TextIO
from uuid import uuid4

from ..simulation.baseline import Baseline
from ..memory.repository import MemoryRepository
from ..memory.session import ResidentMemory
from ..graphs import Indicators
from ..replay import Journal, read_journal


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
        self.repo = MemoryRepository(database, self.id)
        self.memories = ResidentMemory(self.repo, sim)
        self.indicators = Indicators(self.repo.db, self.id)
        self.activity = deque(maxlen=12)
        self.curve = []
        self.pending = set()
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
        frame = {
            "session": self.id,
            "revision": self.revision,
            "tick": sim.clock.tick,
            "mode": "live",
            "paused": self.paused,
            "speed": self.speed,
            "finished": sim.clock.tick >= self.end,
            "market_closed": sim.market_closed,
            "map": self.map,
            "agents": residents,
            "curve": list(self.curve),
            "pulses": pulses,
            "activity": list(self.activity),
            "allowed": self.allowed,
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
            self.memories.summarize(sim.clock.tick)
        self.revision += 1
        previous = self.frame
        self.frame = self.capture(pulses)
        if self.journal and not previous["finished"]:
            self.journal.append(
                packet(self.frame, previous), self.frame, self.archive_events, inference
            )
            self.archive_events.clear()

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
            elif event.kind in {"message", "belief", "exposure"}:
                pulses.append({"kind": event.kind, "agent": key})
                if event.kind == "message":
                    item["source_event_id"] = self.memories.receive(event)
                    sender = event.payload.get("sender")
                    if sender in self.sim.world.residents:
                        pulses.append({"kind": "relay", "agent": sender, "other": key})
                self.activity.appendleft(item)
            self.indicators.record(event, self.sim.world.residents.get(key))
            if self.journal:
                self.archive_events.append(
                    item
                    | ({"reason": reasons[key]} if event.kind == "decision" else {})
                )

    def command(self, name: str, value: int | None):
        if name in {"bulletin", "rumeur", "fermer_marche"}:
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
