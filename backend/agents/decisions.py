from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Protocol


class Action(StrEnum):
    FOLLOW_ROUTINE = "FOLLOW_ROUTINE"
    REDUCE_CONTACTS = "REDUCE_CONTACTS"
    STAY_HOME = "STAY_HOME"
    SEEK_CARE = "SEEK_CARE"
    OPEN_SHOP = "OPEN_SHOP"
    CLOSE_SHOP = "CLOSE_SHOP"
    # Scénario étendu seulement.
    GO_HOME = "GO_HOME"
    KEEP_DISTANCE = "KEEP_DISTANCE"
    GET_TESTED = "GET_TESTED"
    BUY_MASK = "BUY_MASK"
    HELP_NEIGHBOR = "HELP_NEIGHBOR"
    GO_SHOPPING = "GO_SHOPPING"
    GO_TO = "GO_TO"
    SHARE_MESSAGE = "SHARE_MESSAGE"
    IGNORE_MESSAGE = "IGNORE_MESSAGE"
    NO_OP = "NO_OP"


ROUTINE = {
    "maintenir": Action.FOLLOW_ROUTINE,
    "reduire": Action.REDUCE_CONTACTS,
    "isoler": Action.STAY_HOME,
    "dispensaire": Action.SEEK_CARE,
    # Actions du scénario étendu : proposées seulement quand le moteur les permet
    # (champ « available » du contexte).
    "rentrer": Action.GO_HOME,
    "distance": Action.KEEP_DISTANCE,
    "tester": Action.GET_TESTED,
    "masque": Action.BUY_MASK,
    "aider": Action.HELP_NEIGHBOR,
    "courses": Action.GO_SHOPPING,
}
EXTENDED = ("rentrer", "distance", "tester", "masque", "aider", "courses")
ENGINE = {action: name for name, action in ROUTINE.items()}
ENGINE.update({Action.OPEN_SHOP: "maintenir", Action.CLOSE_SHOP: "isoler"})


@dataclass(frozen=True)
class Context:
    agent: str
    tick: int
    world_version: int
    observed_through: int
    profile: str
    location: str
    market_open: bool
    care_accessible: bool
    intention: str
    facts: tuple[str, ...] = ()
    memories: tuple[str, ...] = ()
    # Choix en plus de l'action, chacun avec ses valeurs permises :
    # (("croyance", (...)), ("prevenir", (...)), ("aller", (...))).
    choices: tuple[tuple[str, tuple[str, ...]], ...] = ()
    # Actions étendues réalisables à cet instant (scénario étendu) ; non montré
    # aux modèles, qui reçoivent la liste des actions permises.
    available: tuple[str, ...] = ()


@dataclass(frozen=True)
class Proposal:
    action: Action
    reason: str
    evidence: dict


class DecisionProvider(Protocol):
    async def decide(
        self, context: Context, allowed_actions: tuple[Action, ...]
    ) -> Proposal: ...


def observed_context(context):
    data = asdict(context)
    del data["market_open"]
    del data["care_accessible"]
    del data["available"]
    if data["choices"]:
        data["choices"] = {name: list(values) for name, values in data["choices"]}
    else:
        del data["choices"]
    return data


class Rules:
    async def decide(self, context, allowed_actions):
        action = ROUTINE.get(context.intention, Action.NO_OP)
        return Proposal(
            action if action in allowed_actions else Action.NO_OP,
            "Règle du scénario",
            {},
        )


class Structured:
    def __init__(self, engine, resident, profile, stimulus, sources):
        self.engine, self.resident, self.profile = engine, resident, profile
        self.stimulus, self.sources = stimulus, sources

    async def decide(self, context, allowed_actions):
        profile = self.profile | {
            "allowed": [
                name
                for name in self.profile["allowed"]
                if ROUTINE[name] in allowed_actions
            ]
        }
        if not profile["allowed"]:
            raise ValueError("Aucune action structurée compatible")
        action, reason, dialogue = await self.engine.choose(
            self.resident, profile, context.tick, self.stimulus, self.sources
        )
        entry = self.engine.log[-1]
        if entry["status"] != "ok":
            raise ValueError(entry.get("error", entry["status"]))
        return Proposal(ROUTINE[action], reason, entry | {"dialogue": dialogue})


class ActionValidator:
    def validate(self, proposal, context, allowed_actions, current):
        action = proposal.action
        if (
            context.agent != current.agent
            or context.world_version != current.world_version
        ):
            raise ValueError("Version du monde ou agent incompatible")
        if context.observed_through > current.tick or context.tick != current.tick:
            raise ValueError("Observation future ou décision périmée")
        if action not in allowed_actions or action not in current_actions(current):
            raise ValueError("Action interdite ou préconditions non remplies")
        return action


def current_actions(context):
    allowed = [
        Action.FOLLOW_ROUTINE,
        Action.REDUCE_CONTACTS,
        Action.STAY_HOME,
        Action.NO_OP,
    ]
    if context.care_accessible:
        allowed.append(Action.SEEK_CARE)
    if context.profile == "commercant":
        allowed.append(Action.CLOSE_SHOP)
        if context.market_open:
            allowed.append(Action.OPEN_SHOP)
    allowed.extend(ROUTINE[name] for name in EXTENDED if name in context.available)
    return tuple(allowed)


def world_context(sim, resident, intention, facts=(), memories=()):
    tick = sim.clock.tick
    hours = sim.data["places"].get("dispensaire", {}).get("open_hours", ())
    return Context(
        resident.id,
        tick,
        tick,
        tick,
        resident.profile,
        resident.location,
        not sim.market_closed,
        len(hours) == 2 and hours[0] <= tick % 24 < hours[1],
        intention,
        tuple(facts),
        tuple(memories)[:5],
        available=sim.available_actions(resident)
        if getattr(sim, "extended", False)
        else (),
    )


async def resolve(provider, context, allowed_actions, current):
    validator = ActionValidator()
    try:
        result = await provider.decide(context, allowed_actions)
        validator.validate(result, context, allowed_actions, current)
        return result, "accepted"
    except (ValueError, OSError, TimeoutError, TypeError, KeyError) as exc:
        fallback = await Rules().decide(current, current_actions(current))
        validator.validate(fallback, current, current_actions(current), current)
        return Proposal(
            fallback.action, fallback.reason, {"error": str(exc)}
        ), "fallback"
