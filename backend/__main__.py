"""Commandes de développement du projet."""

import argparse
import json
from pathlib import Path
from collections.abc import Mapping, Sequence
from urllib.request import ProxyHandler, build_opener

import yaml

from .config import Models, load_run
from .ports import Clock, EventBus
from .simulation.report import run_baseline


class SmokeClock:
    tick = 0

    def advance(self) -> None:
        self.tick += 1


class ConsoleEvents:
    def publish(self, event: Mapping[str, object]) -> None:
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
    parser.add_argument(
        "command", choices=("smoke", "baseline", "models", "replay", "experiments")
    )
    parser.add_argument("--config", type=Path)
    parser.add_argument(
        "--map", type=Path, default=Path("configs/scenarios/corvale_map.yaml")
    )
    parser.add_argument("--output", type=Path, default=Path("results/baseline"))
    parser.add_argument("--population", type=int)
    parser.add_argument("--resident")
    parser.add_argument("--database", type=Path)
    parser.add_argument("--model", choices=("seir_spatial", "sir_constant"))
    args = parser.parse_args(argv)
    config = args.config or Path("configs/runs") / (
        "baseline.yaml" if args.command == "baseline" else "smoke.yaml"
    )
    try:
        if args.command == "smoke":
            smoke(config, SmokeClock(), ConsoleEvents())
        elif args.command == "baseline":
            result = run_baseline(
                load_run(config),
                args.map,
                args.output,
                args.population,
                args.resident,
                args.model,
                args.database,
            )
            print(json.dumps(result, ensure_ascii=False))
        elif args.command == "models":
            check_models(load_run(config).models)
        else:
            milestone = "M10" if args.command == "replay" else "M12"
            parser.exit(2, f"{args.command} sera disponible au jalon {milestone}.\n")
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        yaml.YAMLError,
    ) as error:
        parser.exit(2, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
