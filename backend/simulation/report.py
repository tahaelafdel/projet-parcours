"""Exécute la baseline et produit les traces locales de M02."""

import csv
import json
from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory

from ..config import Run
from .baseline import Baseline
from .world import Scenario


def run_baseline(
    run: Run,
    map_path: Path,
    output: Path,
    population: int | None,
    resident_id: str | None,
    model: str | None,
) -> dict[str, object]:
    if run.roles["small"] or run.roles["large"]:
        raise ValueError("La baseline requiert exclusivement des agents à règles")
    if run.mode != "sync":
        raise ValueError("La baseline M02 utilise le mode sync")
    if population is not None:
        if population < 2:
            raise ValueError("La population doit permettre les deux cas initiaux")
        run = replace(
            run,
            population=population,
            roles={"rule": population, "small": 0, "large": 0},
        )
    if model is not None:
        run = replace(run, epidemic_model=model)
    if output.exists():
        raise FileExistsError(f"Dossier de sortie déjà présent : {output}")
    sim = Baseline(Scenario(run, map_path))
    residents = sim.world.residents
    if resident_id and resident_id not in residents:
        raise ValueError(f"Habitant inconnu dans cette population : {resident_id}")
    resident = residents[resident_id] if resident_id else next(iter(residents.values()))
    total_ticks = run.scenario["clock"]["days"] * 1440 // sim.clock.tick_minutes
    event_count = 0
    peak = sim.curve_point()["I"]
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as scratch:
        staged = Path(scratch) / "run"
        staged.mkdir()
        with (
            (staged / "courbe.csv").open("w", newline="", encoding="utf-8") as health,
            (staged / "trajectoire.csv").open(
                "w", newline="", encoding="utf-8"
            ) as route,
            (staged / "evenements.jsonl").open(
                "w", encoding="utf-8", newline="\n"
            ) as journal,
        ):
            curve = csv.DictWriter(health, fieldnames=("tick", "S", "E", "I", "R"))
            curve.writeheader()
            trajectory = csv.writer(route)
            trajectory.writerow(
                (
                    "tick",
                    "resident_id",
                    "location",
                    "health",
                    "action",
                    "cause_presumee",
                    "confiance_dispensaire",
                )
            )

            def snapshot() -> None:
                nonlocal peak
                point = sim.curve_point()
                peak = max(peak, point["I"])
                curve.writerow(point)
                trajectory.writerow(
                    (
                        sim.clock.tick,
                        resident.id,
                        resident.location,
                        resident.state,
                        resident.action,
                        resident.beliefs["cause_presumee"],
                        resident.trust,
                    )
                )

            snapshot()
            for _ in range(total_ticks):
                for event in sim.step():
                    event_count += 1
                    journal.write(json.dumps(asdict(event), ensure_ascii=False) + "\n")
                snapshot()
        summary = {
            "scenario": run.scenario["id"],
            "model": run.epidemic_model,
            "seed": run.seed,
            "population": run.population,
            "ticks": total_ticks,
            "events": event_count,
            "resident": resident.id,
            "peak_infectious": peak,
            "cumulative_infections": run.population - sim.curve_point()["S"],
            "llm_calls": 0,
        }
        (staged / "resume.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        staged.rename(output.absolute())
    return summary
