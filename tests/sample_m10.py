"""Produit une démonstration complète de Corvale avec les règles locales."""

import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from backend.api.session import Live, Replay
from backend.config import load_run
from backend.replay import Journal, digest
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario


if __name__ == "__main__":
    target, database, *archives = map(Path, sys.argv[1:])
    config = Path("configs/runs/baseline.yaml")
    run = load_run(config)
    sim = Baseline(Scenario(run, Path("configs/scenarios/corvale_map.yaml")))
    from backend.api.app import replay_metadata

    with target.open("x", encoding="utf-8") as stream:
        live = Live(
            sim, None, database, Journal(stream, replay_metadata(config, run, False))
        )
        originals = [digest(live.frame)]
        try:
            for _ in range(live.end):
                live.update(advance=True)
                originals.append(digest(live.frame))
        finally:
            live.repo.close()
    replay = Replay(target)
    assert [digest(frame) for frame in replay.frames] == originals
    if archives:
        with ZipFile(archives[0], "x", compression=ZIP_DEFLATED) as archive:
            archive.write(target, "Corvale.jsonl")
            archive.write(database, "audit.sqlite3")
        with ZipFile(archives[0]) as archive:
            assert archive.testzip() is None
    print(f"M10_OK frames={len(originals)} hash={digest(originals)}")
