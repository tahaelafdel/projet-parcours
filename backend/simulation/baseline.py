"""Baseline déterministe de Corvale avec événements en temps simulé."""

from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from hashlib import sha256
from itertools import combinations
from math import exp
from random import Random
from typing import Literal

from ..agents.decisions import ENGINE, ActionValidator, world_context
from ..agents.language import TEMPLATES

from .world import Contact, DiseaseState as State, Resident, Scenario, build_world

EventKind = Literal[
    "movement",
    "contact",
    "exposure",
    "health",
    "message",
    "belief",
    "decision",
    "test",
    "masque",
]


@dataclass
class SimulationClock:
    tick_minutes: int
    tick: int = 0

    def advance(self) -> None:
        self.tick += 1


@dataclass(frozen=True)
class Event:
    tick: int
    kind: EventKind
    agent_id: str | None
    payload: dict[str, object]


def decision_reason(resident: Resident) -> tuple[str, str]:
    if (
        resident.severe
        and resident.state == State.INFECTIOUS
        and resident.routine != "dispensaire"
    ):
        return "dispensaire", "État infectieux et symptômes marqués dans la simulation."
    if resident.beliefs["cause_presumee"] == "contact_rapproche":
        if (
            resident.profile in ("parent", "vulnerable")
            or resident.beliefs.get("aide") == "oui"
        ):
            return (
                "isoler",
                "Contacts rapprochés retenus et profil ou aide favorable à l’isolement.",
            )
        if resident.profile != "commercant" or resident.trust >= 0.60:
            return (
                "reduire",
                "Contacts rapprochés retenus et réduction compatible avec la routine.",
            )
    return "maintenir", "Aucun critère de changement de routine n’est rempli."


class Baseline:
    def __init__(self, scenario: Scenario):
        self.scenario = scenario
        self.data = scenario.run.scenario
        self.world = build_world(scenario)
        self.clock = SimulationClock(self.data["clock"]["tick_minutes"])
        if self.clock.tick_minutes != 60:
            raise ValueError("La baseline de Corvale exige des pas horaires")
        self.disease = self.data["disease"]
        self.sir = scenario.run.epidemic_model == "sir_constant"
        self.market_closed = False
        # Modèle de communication optionnel : portée directe d'une annonce à la
        # ville et bouche-à-oreille. Absent du scénario d'origine.
        self.comm = self.data.get("communication") or {}
        self.told: set = set()
        self.autonomous: set = set()
        # Actions étendues (scénario « Corvale étendu ») : masques, tests,
        # distance, aide au voisin. Absentes des autres scénarios, dont le
        # comportement reste identique.
        self.ext = self.data.get("extended_actions") or {}
        self.extended = bool(self.ext)
        self.extra: dict[str, dict] = {}
        self.mask_stock = int(self.ext.get("masques_par_jour", 0))
        self.distribution_until = -1
        self.campaign_until = -1
        self.crowd: Counter = Counter()
        initial = self.disease["initial_infectious"]
        if (
            len(set(initial)) != len(initial)
            or not set(initial) <= self.world.residents.keys()
        ):
            raise ValueError(
                "Les cas initiaux doivent désigner des habitants distincts de cette population"
            )
        for resident_id in initial:
            resident = self.world.residents[resident_id]
            resident.state = State.INFECTIOUS
            resident.severe = (
                self.draw("maladie", 0, resident_id, "gravite")
                < self.disease["p_severe_per_infection"]
            )

    goals: dict | None = None

    def draw(self, stream: str, tick: int, subject: str, kind: str) -> float:
        seed = self.scenario.run.seed
        prefix = sha256(f"m00:v1:{seed}:{stream}".encode()).digest()[:8]
        key = sha256(prefix + f":{tick}:{subject}:{kind}".encode()).digest()[:8]
        return Random(int.from_bytes(key, "big")).random()

    def communications(self, day: int, minute: int) -> Iterator[Event]:
        for entry in self.data["events"]:
            if (entry["day"], entry["hour"] * 60) == (day, minute):
                yield from self.broadcast(entry)

    def broadcast(self, entry: dict) -> Iterator[Event]:
        tick = self.clock.tick
        audience = entry["audience"]
        recipients = sorted(
            r.id
            for r in self.world.residents.values()
            if audience in ("ville", r.profile)
        )
        reach = self.comm.get("reach")
        if reach is not None and audience == "ville":
            recipients = [
                r
                for r in recipients
                if self.draw("communication", tick, r, "portee:" + entry["id"]) < reach
            ]
        relays = {}
        if entry.get("claim") == "puits":
            for sender in recipients:
                for target in self.world.social[sender]:
                    if target not in recipients:
                        relays.setdefault(target, sender)
            recipients = sorted(
                set(recipients).union(*(self.world.social[r] for r in recipients))
            )
        for resident_id in recipients:
            resident = self.world.residents[resident_id]
            yield Event(
                tick,
                "message",
                resident_id,
                {
                    "source": entry["id"],
                    "claim": entry.get("claim"),
                    "aid": entry.get("aid"),
                    "sender": relays.get(resident_id, "institution:" + entry["id"]),
                    "sent_tick": tick,
                    "trust": min(resident.trust, 0.35)
                    if entry.get("claim") == "puits"
                    else resident.trust,
                },
            )
            yield from self.adopt(resident, entry, tick)

    def adopt(self, resident: Resident, entry: dict, tick: int) -> Iterator[Event]:
        """Mise à jour des croyances d'un destinataire selon sa confiance."""
        updates = {}
        if "aid" in entry:
            updates["aide"] = "oui" if entry["aid"] else "non"
        if (
            entry.get("claim") == "puits"
            and resident.trust < 0.60
            and resident.profile != "sceptique"
        ):
            updates.update(
                cause_presumee="puits",
                gravite_percue="moderee",
                geste_preconise="reduire",
            )
        if (
            entry.get("claim") == "contact_rapproche"
            and resident.trust >= 0.50
            and resident.profile != "sceptique"
        ):
            updates.update(
                cause_presumee="contact_rapproche",
                gravite_percue="moderee",
                geste_preconise="reduire",
            )
        changes = {k: v for k, v in updates.items() if resident.beliefs.get(k) != v}
        if changes:
            resident.beliefs.update(changes)
            yield Event(
                tick,
                "belief",
                resident.id,
                {
                    "source": entry["id"],
                    "changes": changes,
                    "trust": resident.trust,
                    "cause_accurate": resident.beliefs["cause_presumee"]
                    == self.data["beliefs"]["cause_truth"],
                },
            )

    def warn(
        self,
        sender: str,
        target: str,
        claim: str | None,
        tick: int,
        text: str | None = None,
    ) -> Iterator[Event]:
        """Un habitant parle à un proche. `claim` est la cause portée par le
        message (None s'il est vague). Un destinataire confié à un modèle lit le
        texte et décide lui-même ; les autres appliquent leurs seuils."""
        resident = self.world.residents[target]
        entry = {"id": f"alerte:{sender}:{tick}", "claim": claim}
        payload = {
            "source": entry["id"],
            "claim": claim,
            "aid": None,
            "sender": sender,
            "sent_tick": tick,
            "trust": min(resident.trust, 0.35) if claim == "puits" else resident.trust,
        }
        if text:
            payload["text"] = text
        yield Event(tick, "message", target, payload)
        if claim and target not in self.autonomous:
            yield from self.adopt(resident, entry, tick)

    def word_of_mouth(self, tick: int) -> Iterator[Event]:
        """Bouche-à-oreille des habitants à règles, aux heures de décision."""
        relay = self.comm.get("relay", 0)
        if not relay:
            return
        for sender in sorted(self.world.residents):
            claim = self.world.residents[sender].beliefs["cause_presumee"]
            if claim not in TEMPLATES or sender in self.autonomous:
                continue
            for target in sorted(self.world.social[sender]):
                key = (sender, target, claim)
                if key in self.told:
                    continue
                if (
                    self.draw("communication", tick, sender, f"relais:{target}:{claim}")
                    < relay
                ):
                    self.told.add(key)
                    yield from self.warn(sender, target, claim, tick, TEMPLATES[claim])

    def destination(self, resident: Resident, minute: int) -> str:
        if not self.extended or self.sir:
            return self.base_destination(resident, minute)
        target = self.extended_destination(resident, minute)
        if target is None:
            target = self.base_destination(resident, minute)
        if (
            resident.action == "distance"
            and target != resident.home
            and self.crowd.get(target, 0) >= int(self.ext.get("seuil_foule", 6))
        ):
            return resident.home
        return target

    def base_destination(self, resident: Resident, minute: int) -> str:
        if self.sir:
            return resident.home
        if resident.action == "isoler":
            return resident.home
        if resident.action == "dispensaire":
            return "dispensaire" if 8 * 60 <= minute < 16 * 60 else resident.home
        goal = (self.goals or {}).get(resident.id)
        if goal and self.clock.tick < goal[1]:
            hours = self.data["places"].get(goal[0], {}).get("open_hours")
            if (
                hours
                and hours[0] * 60 <= minute < hours[1] * 60
                and not (goal[0] == "marche" and self.market_closed)
            ):
                return goal[0]
        if resident.action == "reduire" and (
            minute >= 12 * 60 or resident.profile == "parent"
        ):
            return resident.home
        if resident.routine == "ecole":
            return "ecole" if minute // 60 in (8, 15) else resident.home
        if resident.routine == "quartier":
            return (
                f"carrefour_{resident.district.rsplit('_', 1)[-1]}"
                if 9 * 60 <= minute < 11 * 60
                else resident.home
            )
        if resident.routine == "marche" and self.market_closed:
            return resident.home
        hours = self.data["places"].get(resident.routine, {}).get("open_hours")
        return (
            resident.routine
            if hours and hours[0] * 60 <= minute < hours[1] * 60
            else resident.home
        )

    # --- Actions étendues -------------------------------------------------

    def status(self, resident_id: str) -> dict:
        return self.extra.setdefault(
            resident_id,
            {"masque_jusqu": -1, "teste": -(10**6), "resultat": "", "positif": -1},
        )

    def masked(self, resident_id: str) -> bool:
        return self.status(resident_id)["masque_jusqu"] > self.clock.tick

    def open_at(self, place: str, minute: int) -> bool:
        if place == "centre_depistage" and self.campaign_until > self.clock.tick:
            return True
        hours = self.data["places"].get(place, {}).get("open_hours")
        if not hours or (place == "marche" and self.market_closed):
            return False
        return hours[0] * 60 <= minute < hours[1] * 60

    def known_positive(self, resident_id: str) -> bool:
        tick = self.status(resident_id)["positif"]
        return tick >= 0 and self.clock.tick - tick < int(
            self.ext.get("isolement_positif", 168)
        )

    def vulnerable_neighbor(self, resident: Resident) -> str | None:
        for other in sorted(self.world.social.get(resident.id, ())):
            if (
                other != resident.id
                and self.world.residents[other].profile == "vulnerable"
            ):
                return other
        return None

    def available_actions(self, resident: Resident) -> tuple[str, ...]:
        """Actions étendues réalisables par un habitant à cet instant."""
        tick = self.clock.tick
        minute = (tick * self.clock.tick_minutes) % 1440
        status = self.status(resident.id)
        options = []
        if resident.location != resident.home:
            options.append("rentrer")
        options.append("distance")
        if self.open_at("centre_depistage", minute) and tick - status["teste"] >= 24:
            options.append("tester")
        if (
            self.open_at("pharmacie", minute)
            and self.mask_stock > 0
            and not self.masked(resident.id)
        ):
            options.append("masque")
        if resident.profile != "vulnerable" and self.vulnerable_neighbor(resident):
            options.append("aider")
        if self.open_at("marche", minute):
            options.append("courses")
        return tuple(options)

    def rule(self, resident: Resident) -> tuple[str, str]:
        """Règle de décision : celle d'origine, enrichie dans le scénario étendu."""
        if not self.extended:
            return decision_reason(resident)
        if self.known_positive(resident.id):
            return "isoler", "Test positif connu : isolement à domicile."
        action, reason = decision_reason(resident)
        if action == "dispensaire":
            return action, reason
        options = self.available_actions(resident)
        if resident.state == State.INFECTIOUS and "tester" in options:
            return "tester", "Symptômes : test au centre de dépistage."
        if (
            resident.profile == "vulnerable"
            and resident.beliefs["cause_presumee"] == "contact_rapproche"
            and "masque" in options
        ):
            return (
                "masque",
                "Personne vulnérable qui retient les contacts : achat d'un masque.",
            )
        neighbor = self.vulnerable_neighbor(resident) if "aider" in options else None
        if neighbor and self.world.residents[neighbor].state == State.INFECTIOUS:
            return "aider", "Voisin vulnérable malade : visite et provisions."
        return action, reason

    def extended_destination(self, resident: Resident, minute: int) -> str | None:
        action = resident.action
        if action == "rentrer":
            return resident.home
        if action == "tester":
            if self.clock.tick - self.status(resident.id)[
                "teste"
            ] >= 24 and self.open_at("centre_depistage", minute):
                return "centre_depistage"
            return None
        if action == "masque":
            if not self.masked(resident.id) and self.open_at("pharmacie", minute):
                return "pharmacie"
            return None
        if action == "aider":
            neighbor = self.vulnerable_neighbor(resident)
            if neighbor and 9 * 60 <= minute < 18 * 60:
                return self.world.residents[neighbor].home
            return resident.home
        if action == "courses":
            return "marche" if self.open_at("marche", minute) else resident.home
        return None

    def extended_effects(self, resident: Resident, tick: int) -> Iterator[Event]:
        """Achat ou don de masque, test de dépistage, à l'arrivée sur le lieu."""
        status = self.status(resident.id)
        if not self.masked(resident.id):
            source = None
            if (
                resident.action == "masque"
                and resident.location == "pharmacie"
                and self.mask_stock > 0
            ):
                self.mask_stock -= 1
                source = "achat"
            elif resident.location == "marche" and self.distribution_until > tick:
                source = "distribution"
            if source:
                status["masque_jusqu"] = tick + int(self.ext.get("duree_masque", 72))
                yield Event(
                    tick,
                    "masque",
                    resident.id,
                    {
                        "location": resident.location,
                        "stock_restant": self.mask_stock,
                        "source": source,
                    },
                )
        if (
            resident.action == "tester"
            and resident.location == "centre_depistage"
            and tick - status["teste"] >= 24
        ):
            status["teste"] = tick
            sensitivity = self.ext.get("sensibilite", {"I": 0.95, "E": 0.5})
            chance = float(sensitivity.get(str(resident.state), 0.0))
            positive = self.draw("depistage", tick, resident.id, "test") < chance
            status["resultat"] = "positif" if positive else "negatif"
            if positive:
                status["positif"] = tick
            yield Event(
                tick,
                "test",
                resident.id,
                {"result": status["resultat"], "location": resident.location},
            )

    def contact_factor(self, a: str, b: str) -> float:
        masks = self.masked(a) + self.masked(b)
        factor = (1.0, 0.6, 0.4)[masks]
        residents = self.world.residents
        if "distance" in (residents[a].action, residents[b].action):
            factor *= 0.5
        return round(factor, 3)

    def distribute_masks(self) -> None:
        """Intervention : masques gratuits au marché pendant 24 h."""
        self.distribution_until = self.clock.tick + 24

    def testing_campaign(self) -> None:
        """Intervention : centre de dépistage ouvert jour et nuit pendant 24 h."""
        self.campaign_until = self.clock.tick + 24

    def interactions(self) -> Iterator[Event]:
        tick = self.clock.tick
        start_states = {r.id: r.state for r in self.world.residents.values()}
        contacts: dict[str, list[Contact]] = defaultdict(list)
        if not self.sir:
            groups: dict[str, list[str]] = defaultdict(list)
            for resident in self.world.residents.values():
                groups[resident.location].append(resident.id)
            for location, group in sorted(groups.items()):
                for a, b in combinations(sorted(group), 2):
                    contact = (
                        Contact(
                            a,
                            b,
                            location,
                            self.clock.tick_minutes,
                            self.contact_factor(a, b),
                        )
                        if self.extended
                        else Contact(a, b, location, self.clock.tick_minutes)
                    )
                    yield Event(
                        tick,
                        "contact",
                        a,
                        {
                            "with": b,
                            "location": location,
                            "duration_minutes": contact.duration_minutes,
                            "intensity": contact.intensity,
                        },
                    )
                    if (
                        start_states[a] == State.SUSCEPTIBLE
                        and start_states[b] == State.INFECTIOUS
                    ):
                        contacts[a].append(contact)
                    elif (
                        start_states[b] == State.SUSCEPTIBLE
                        and start_states[a] == State.INFECTIOUS
                    ):
                        contacts[b].append(contact)
        prevalence = sum(
            state == State.INFECTIOUS for state in start_states.values()
        ) / len(start_states)
        p = self.disease["p_per_infectious_contact_tick"]
        for resident in self.world.residents.values():
            original = start_states[resident.id]
            next_state = original
            elapsed = tick - resident.since
            if original == State.SUSCEPTIBLE:
                if self.sir:
                    chance = 1 - exp(
                        -p * self.disease["sir_contacts_per_resident_tick"] * prevalence
                    )
                else:
                    dose = sum(
                        c.duration_minutes / self.clock.tick_minutes * c.intensity
                        for c in contacts[resident.id]
                    )
                    chance = 1 - (1 - p) ** dose
                if (
                    chance > 0
                    and self.draw("maladie", tick, resident.id, "exposition") < chance
                ):
                    next_state = State.INFECTIOUS if self.sir else State.EXPOSED
                    resident.severe = (
                        self.draw("maladie", tick, resident.id, "gravite")
                        < self.disease["p_severe_per_infection"]
                    )
                    yield Event(
                        tick,
                        "exposure",
                        resident.id,
                        {
                            "model": self.scenario.run.epidemic_model,
                            "infectious_contacts": len(contacts[resident.id]),
                        },
                    )
            elif (
                original == State.EXPOSED
                and elapsed >= self.disease["incubation_ticks"]
            ):
                next_state = State.INFECTIOUS
            elif (
                original == State.INFECTIOUS
                and elapsed >= self.disease["infectious_ticks"]
            ):
                next_state = State.RECOVERED
            if next_state != original:
                resident.state, resident.since = next_state, tick
                yield Event(
                    tick,
                    "health",
                    resident.id,
                    {"from": original, "to": next_state, "severe": resident.severe},
                )

    def step(
        self,
        on_decision: Callable[[str, str], None] | None = None,
        recall: Callable[[Resident], tuple[str, str] | None] | None = None,
        overrides: dict | None = None,
        on_validation: Callable[[dict], None] | None = None,
    ) -> Iterator[Event]:
        tick = self.clock.tick
        day, minute = divmod(tick * self.clock.tick_minutes, 1440)
        if not self.sir:
            yield from self.communications(day + 1, minute)
            if self.comm and minute in {
                hour * 60 for hour in self.data["clock"]["decision_hours"]
            }:
                yield from self.word_of_mouth(tick)
            deciding = minute in {
                hour * 60 for hour in self.data["clock"]["decision_hours"]
            }
            if self.extended:
                if minute == 0:
                    self.mask_stock = int(self.ext.get("masques_par_jour", 0))
                self.crowd = Counter(r.location for r in self.world.residents.values())
            for resident in self.world.residents.values():
                # Hors heure de décision, seule une décision tardive d'un modèle
                # (mode asynchrone) peut changer l'action d'un habitant.
                if deciding or (overrides and resident.id in overrides):
                    reason = "Décision tardive refusée : action précédente conservée."
                    if deciding:
                        resident.action, reason = self.rule(resident)
                        if recall and resident.action == "maintenir":
                            recalled = recall(resident)
                            if recalled:
                                resident.action, reason = recalled
                    if overrides and resident.id in overrides:
                        proposal, context, allowed = overrides[resident.id]
                        current = world_context(self, resident, resident.action)
                        verdict = {
                            "agent": resident.id,
                            "tick": tick,
                            "action": proposal.action,
                            "observed_through": context.observed_through,
                            "world_version": context.world_version,
                            "current_version": current.world_version,
                            "allowed": list(allowed),
                        }
                        try:
                            action = ActionValidator().validate(
                                proposal, context, allowed, current
                            )
                            resident.action = ENGINE.get(action, resident.action)
                            reason = proposal.reason
                            verdict["status"] = "accepted"
                        except ValueError as error:
                            verdict.update(status="fallback", error=str(error))
                        if on_validation:
                            on_validation(verdict)
                    if on_decision:
                        on_decision(resident.id, reason)
                    resident.beliefs["intention_precaution"] = (
                        resident.action
                        if resident.action != "dispensaire"
                        else "reduire"
                    )
                    yield Event(
                        tick, "decision", resident.id, {"action": resident.action}
                    )
                target = self.destination(resident, minute)
                if target != resident.location:
                    route = self.world.route(resident.location, target)
                    resident.location = target
                    yield Event(
                        tick,
                        "movement",
                        resident.id,
                        {"route": route, "destination": target},
                    )
                if self.extended:
                    yield from self.extended_effects(resident, tick)
        self.clock.advance()
        # Les transitions sont datées à la fin du pas, à partir des états avant transition.
        yield from self.interactions()

    def curve_point(self) -> dict[str, int]:
        counts = Counter(r.state for r in self.world.residents.values())
        return {
            "tick": self.clock.tick,
            **{state.value: counts[state] for state in State},
        }
