"""Lecture et validation des configurations du projet."""

import os
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml


def object_mapping(name: str | Path, value: object) -> dict[str, Any]:
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
        raise ValueError(f"{name}: un objet YAML à clés textuelles est attendu")
    return value


def mapping(path: Path) -> dict[str, Any]:
    return object_mapping(path, yaml.safe_load(path.read_text(encoding="utf-8")))


def integer(name: str, value: object, minimum: int) -> int:
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name}: entier attendu, minimum {minimum}")
    return value


def string(name: str, value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name}: texte non vide attendu")
    return value.strip()


@dataclass(frozen=True)
class Models:
    base_url: str
    store: Path
    small: str
    large: str


@dataclass(frozen=True)
class Run:
    population: int
    roles: dict[str, int]
    seed: int
    mode: str
    epidemic_model: str
    scenario: dict[str, Any]
    models: Models


def load_run(path: Path) -> Run:
    data = mapping(path)
    population = integer("population", data.get("population"), 1)
    seed = integer("seed", data.get("seed"), 0)
    raw_roles = data.get("roles")
    if not isinstance(raw_roles, dict) or set(raw_roles) != {"rule", "small", "large"}:
        raise ValueError("roles: clés rule, small et large attendues")
    roles = {name: integer(name, count, 0) for name, count in raw_roles.items()}
    if sum(roles.values()) != population:
        raise ValueError("roles: le total doit égaler la population")
    mode = string("mode", data.get("mode"))
    if mode not in ("sync", "async"):
        raise ValueError("mode: sync ou async attendu")
    scenario = mapping(path.parent / string("scenario", data.get("scenario")))
    if scenario.get("fictional") is not True:
        raise ValueError("scenario: monde fictif attendu")
    string("scenario.id", scenario.get("id"))
    clock = object_mapping("scenario.clock", scenario.get("clock"))
    integer("days", clock.get("days"), 1)
    tick_minutes = integer("tick_minutes", clock.get("tick_minutes"), 1)
    if 1440 % tick_minutes:
        raise ValueError("tick_minutes: doit diviser une journée")
    disease = object_mapping("scenario.disease", scenario.get("disease"))
    epidemic = string("epidemic_model", data.get("epidemic_model"))
    if epidemic not in ("seir_spatial", "sir_constant") or epidemic not in (
        disease.get("reference_model"),
        disease.get("mechanical_control"),
    ):
        raise ValueError("epidemic_model: modèle absent du scénario")
    for key in ("incubation_ticks", "infectious_ticks"):
        integer(key, disease.get(key), 1)
    for key in (
        "p_per_infectious_contact_tick",
        "p_severe_per_infection",
        "sir_contacts_per_resident_tick",
    ):
        value = disease.get(key)
        if (
            type(value) not in (int, float)
            or (isinstance(value, float) and not isfinite(value))
            or value < 0
            or (key.startswith("p_") and value > 1)
        ):
            raise ValueError(f"disease.{key}: valeur hors domaine")
    model_config = mapping(path.parent / string("models", data.get("models")))
    if model_config.get("provider") != "ollama":
        raise ValueError("models.provider: ollama attendu")
    base_url = string(
        "base_url", os.getenv("FIEVRE_OLLAMA_URL", model_config.get("base_url"))
    ).rstrip("/")
    url = urlsplit(base_url)
    if (
        url.scheme not in ("http", "https")
        or not url.hostname
        or url.username
        or url.password
        or url.query
        or url.fragment
    ):
        raise ValueError(
            "base_url: URL HTTP(S) sans authentification ni paramètres attendue"
        )
    small = string("small", os.getenv("FIEVRE_SMALL_MODEL", model_config.get("small")))
    large = string("large", os.getenv("FIEVRE_LARGE_MODEL", model_config.get("large")))
    if small == large:
        raise ValueError("models: deux modèles distincts sont requis")
    store = Path(
        string(
            "model_store", os.getenv("OLLAMA_MODELS", model_config.get("model_store"))
        )
    )
    return Run(
        population,
        roles,
        seed,
        mode,
        epidemic,
        scenario,
        Models(base_url, store, small, large),
    )
