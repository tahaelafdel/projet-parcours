"""Commandes de développement du projet."""

import argparse
import json
from pathlib import Path
from typing import Sequence
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

import yaml

from .config import Models, load_run
from .ports import Clock, EventBus


class SmokeClock:
    tick = 0

    def advance(self) -> None:
        self.tick += 1


class ConsoleEvents:
    def publish(self, event) -> None:
        print(json.dumps(dict(event), ensure_ascii=False))


def smoke(path: Path, clock: Clock, bus: EventBus) -> None:
    run = load_run(path)
    clock.advance()
    bus.publish(
        {
            "status": "ok",
            "scenario": run.scenario["id"],
            "configured_population": run.population,
            "active_agents": 0,
            "seed": run.seed,
            "mode": run.mode,
            "tick": clock.tick,
            "llm_calls": 0,
        }
    )


def check_models(models: Models) -> None:
    with build_opener(ProxyHandler({})).open(
        f"{models.base_url}/api/tags", timeout=5
    ) as response:
        installed = {item["name"]: item for item in json.load(response)["models"]}
    names = (models.small, models.large)
    if any(name not in installed for name in names):
        raise ValueError(
            "Ollama: modèles manquants : "
            + ", ".join(name for name in names if name not in installed)
        )
    sizes = [installed[name]["details"]["parameter_size"] for name in names]
    if sizes[0] == sizes[1]:
        raise ValueError("Ollama: les deux modèles déclarent la même taille")
    print(json.dumps(dict(zip(names, sizes, strict=True))))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("smoke", "models", "replay", "experiments"))
    parser.add_argument("--config", type=Path, default=Path("configs/runs/smoke.yaml"))
    args = parser.parse_args(argv)
    try:
        if args.command == "smoke":
            smoke(args.config, SmokeClock(), ConsoleEvents())
        elif args.command == "models":
            check_models(load_run(args.config).models)
        else:
            milestone = "M10" if args.command == "replay" else "M12"
            parser.exit(2, f"{args.command} sera disponible au jalon {milestone}.\n")
    except (
        OSError,
        URLError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        yaml.YAMLError,
    ) as error:
        parser.exit(2, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
