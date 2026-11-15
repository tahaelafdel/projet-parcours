"""Exécute un run local avec le moteur et l’ordonnanceur de la passerelle."""

from dataclasses import replace
from pathlib import Path

from backend.agents.benchmark_m07 import StructuredBenchmark
from backend.agents.decisions import ROUTINE
from backend.agents.scheduler import Request, Scheduler
from backend.api.app import (
    MAP_CONFIG,
    MODEL_CONFIG,
    PROFILE_CONFIG,
    decision_context,
    replay_metadata,
    scheduled_step,
)
from backend.api.session import Live
from backend.config import load_run, mapping
from backend.replay import Journal, digest
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario


async def all_large_step(live, scheduler, model):
    tick = live.sim.clock.tick
    if tick % 24 not in live.sim.data["clock"]["decision_hours"]:
        return {}
    proposals = {}
    for agent in sorted(live.sim.world.residents):
        context = decision_context(live, agent)
        request = Request(
            context,
            StructuredBenchmark(model["model"], model["port"], model["sha256"]),
            tuple(ROUTINE.values()),
            8,
        )
        proposals.update(
            await scheduler.collect(
                [request], lambda agent: decision_context(live, agent)
            )
        )
    return proposals


async def record(
    target,
    database,
    hybrid,
    *,
    require_episode=True,
    verify_models=True,
    reduced=False,
    all_large=False,
    seed=None,
    bulletin_day=None,
):
    if all_large and not (hybrid and reduced):
        raise ValueError(
            "Le pilote Gemma 4B exige une population réduite et un ordonnanceur"
        )
    config = Path("configs/runs/baseline.yaml")
    run = load_run(config)
    if seed is not None:
        run = replace(run, seed=seed)
    if bulletin_day is not None:
        events = [
            event | {"day": bulletin_day}
            if event["id"] == "bulletin_dispensaire"
            else event
            for event in run.scenario["events"]
        ]
        run = replace(run, scenario=run.scenario | {"events": events})
    metadata = replay_metadata(config, run, hybrid)
    metadata["configuration"]["seed"] = run.seed
    if reduced:
        roles = {
            "rule": 0 if all_large else 12,
            "small": 0,
            "large": 12 if all_large else 0,
        }
        scenario = run.scenario | {"clock": run.scenario["clock"] | {"days": 1}}
        run = replace(run, population=12, roles=roles, scenario=scenario)
        metadata["configuration"].update(population=run.population, roles=roles)
        metadata["scenario"] = scenario
        if all_large:
            metadata["profiles"] = {}
            metadata["policy"] = "all_large"
    sim = Baseline(Scenario(run, MAP_CONFIG))
    scheduler = Scheduler(run.mode) if hybrid else None
    if hybrid:
        models, profiles = mapping(MODEL_CONFIG), mapping(PROFILE_CONFIG)
        last_request, submitted, archived = {}, 0, 0

    with target.open("x", encoding="utf-8") as stream:
        live = Live(sim, None, database, Journal(stream, metadata))
        originals = [digest(live.frame)]
        try:
            for _ in range(live.end):
                if scheduler:
                    if all_large:
                        proposals = await all_large_step(
                            live, scheduler, models["large"]
                        )
                    else:
                        proposals, submitted = await scheduled_step(
                            live,
                            scheduler,
                            models,
                            profiles,
                            last_request,
                            submitted,
                            require_episode=require_episode,
                        )
                    live.update(
                        advance=True,
                        overrides=proposals,
                        inference=scheduler.journal[archived:],
                    )
                    archived = len(scheduler.journal)
                else:
                    live.update(advance=True)
                originals.append(digest(live.frame))
        finally:
            live.repo.close()
            if scheduler:
                await scheduler.close()
    if scheduler:
        successful = {
            row["evidence"]["model"]
            for row in scheduler.journal
            if row["status"] == "accepted"
            and {"model", "prompt", "text"} <= row["evidence"].keys()
        }
        print("Gemma", sorted(successful), dict(scheduler.counters))
        if verify_models:
            expected = (
                {models["large"]["model"]}
                if all_large
                else {models[profile["size"]]["model"] for profile in profiles.values()}
            )
            assert successful == expected
    return originals
