"""État de Corvale, carte et composition de la population."""

from collections import deque
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from ..config import Run, mapping


class DiseaseState(StrEnum):
    SUSCEPTIBLE = "S"
    EXPOSED = "E"
    INFECTIOUS = "I"
    RECOVERED = "R"


@dataclass(frozen=True)
class Location:
    id: str
    x: float
    y: float


@dataclass(frozen=True)
class Contact:
    first: str
    second: str
    location: str
    duration_minutes: int
    intensity: float = 1.0


@dataclass
class Resident:
    id: str
    profile: str
    district: str
    home: str
    routine: str
    location: str
    beliefs: dict[str, str]
    trust: float
    state: DiseaseState = DiseaseState.SUSCEPTIBLE
    since: int = 0
    severe: bool = False
    action: str = "maintenir"


@dataclass(frozen=True)
class Scenario:
    run: Run
    map_path: Path


@dataclass
class WorldState:
    residents: dict[str, Resident] = field(default_factory=dict)
    locations: dict[str, Location] = field(default_factory=dict)
    links: dict[str, set[str]] = field(default_factory=dict)
    social: dict[str, set[str]] = field(default_factory=dict)

    def add_link(self, a: str, b: str) -> None:
        if a not in self.locations or b not in self.locations:
            raise ValueError(f"Lien de carte inconnu {a}, {b}")
        self.links.setdefault(a, set()).add(b)
        self.links.setdefault(b, set()).add(a)

    def route(self, origin: str, destination: str) -> list[str]:
        queue = deque([(origin, [origin])])
        seen = {origin}
        while queue:
            node, path = queue.popleft()
            if node == destination:
                return path
            for neighbor in sorted(self.links.get(node, ())):
                if neighbor not in seen:
                    seen.add(neighbor)
                    queue.append((neighbor, [*path, neighbor]))
        raise ValueError(f"Trajet indisponible de {origin} vers {destination}")


def counts(weights: list[int], population: int) -> list[int]:
    denominator = sum(weights)
    if denominator <= 0 or min(weights) < 0:
        raise ValueError(
            "La répartition des profils exige des poids positifs ou nuls et un total non nul"
        )
    quotients = [divmod(weight * population, denominator) for weight in weights]
    assigned = [floor for floor, _ in quotients]
    missing = population - sum(assigned)
    for idx in sorted(range(len(weights)), key=lambda i: (-quotients[i][1], i))[
        :missing
    ]:
        assigned[idx] += 1
    return assigned


def build_world(scenario: Scenario) -> WorldState:
    data = scenario.run.scenario
    world = WorldState()
    geography = mapping(scenario.map_path)
    for name, (x, y) in geography["locations"].items():
        world.locations[name] = Location(name, x, y)
    for origin, destination in geography["links"]:
        world.add_link(origin, destination)
    # Lieux propres à un scénario (Corvale étendu : pharmacie, centre de dépistage).
    extra = data.get("map_extra") or {}
    for name, (x, y) in extra.get("locations", {}).items():
        world.locations[name] = Location(name, x, y)
    for origin, destination in extra.get("links", []):
        world.add_link(origin, destination)

    def connect(a: str, b: str) -> None:
        if a != b:
            world.social[a].add(b)
            world.social[b].add(a)

    for side, n in (
        ("haut", (scenario.run.population + 1) // 2),
        ("bas", scenario.run.population // 2),
    ):
        district = f"quartier_{side}"
        hub = f"carrefour_{side}"
        roster = [
            (profile, k + 1)
            for profile, count in zip(
                data["profiles"],
                counts([p[side] for p in data["profiles"]], n),
                strict=True,
            )
            for k in range(count)
        ]
        home_count = (n + 1) // 2
        homes: list[list[str]] = [[] for _ in range(home_count)]
        for idx, (profile, number) in enumerate(roster):
            role = profile["id"]
            resident_id = f"{role}_{district}_{number:02}"
            home_idx = idx % home_count
            home = f"domicile_{district}_{home_idx + 1:02}"
            if home not in world.locations:
                base = world.locations[hub]
                world.locations[home] = Location(
                    home,
                    base.x + 0.25 * home_idx,
                    base.y + (1 if side == "haut" else -1),
                )
                world.add_link(home, hub)
            beliefs = dict(data["beliefs"]["initial_default"])
            beliefs.update(data["beliefs"]["initial_by_profile"].get(role, {}))
            world.residents[resident_id] = Resident(
                resident_id,
                role,
                district,
                home,
                profile["routine"],
                home,
                beliefs,
                data["districts"][district]["dispensary_trust"],
            )
            world.social[resident_id] = set()
            homes[home_idx].append(resident_id)
        for idx, occupants in enumerate(homes):
            for resident_id in occupants:
                for other in occupants + homes[(idx + 1) % home_count]:
                    connect(resident_id, other)
        for resident in tuple(world.residents.values()):
            if resident.district == district and resident.profile == "vulnerable":
                neighbor = f"voisin_{district}_{resident.id.rsplit('_', 1)[-1]}"
                if neighbor in world.residents:
                    connect(resident.id, neighbor)

    for location in data["places"]:
        group = sorted(r.id for r in world.residents.values() if r.routine == location)
        for idx, resident_id in enumerate(group):
            connect(resident_id, group[(idx + 1) % len(group)])
    return world
