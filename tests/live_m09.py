"""Serveur local de qualification sur deux scénarios synthétiques."""

import argparse
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn

from backend.api.app import make_app
from backend.simulation.baseline import Event


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=("relay", "broadcast"))
    parser.add_argument("database", type=Path)
    parser.add_argument("--port", type=int, default=18770)
    args = parser.parse_args()
    app = make_app(Path("configs/runs/baseline.yaml"), memory_db=args.database)
    original = app.router.lifespan_context

    @asynccontextmanager
    async def fixture(application):
        async with original(application):
            live = application.state.session
            sim = live.sim
            chosen = {}
            for district in sorted({r.district for r in sim.world.residents.values()}):
                residents = [
                    r for r in sim.world.residents.values() if r.district == district
                ]
                chosen.update({r.id: residents[-1].id for r in residents[:24]})

            def step(*_args, **_kwargs):
                if sim.clock.tick == 71:
                    for agent, relay in chosen.items():
                        sender = (
                            relay if args.case == "relay" else "institution:fixture"
                        )
                        yield Event(
                            71,
                            "message",
                            agent,
                            {
                                "source": "qualification",
                                "sender": sender,
                                "claim": "puits",
                            },
                        )
                        change = dict(
                            cause_presumee="puits",
                            gravite_percue="moderee",
                            geste_preconise="reduire",
                        )
                        sim.world.residents[agent].beliefs.update(change)
                        yield Event(
                            71,
                            "belief",
                            agent,
                            {"source": "qualification", "changes": change},
                        )
                sim.clock.advance()

            sim.step = step
            live.end = 168
            live.paused = True
            yield

    app.router.lifespan_context = fixture
    uvicorn.run(app, host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
