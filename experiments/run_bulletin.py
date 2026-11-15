"""Exécute les dix runs appariés du contraste bulletin M12."""

import argparse
import asyncio
import json
from hashlib import sha256
from pathlib import Path
from subprocess import check_output
from time import perf_counter

from backend.api.sample import record
from backend.api.session import Replay
from backend.config import mapping
from backend.replay import digest
from experiments.analyze import CONDITIONS, MATRIX, analyze


async def campaign(output):
    output.mkdir(parents=True, exist_ok=True)
    files = {
        path.as_posix(): sha256(path.read_bytes()).hexdigest()
        for root in ("backend", "configs", "experiments", "data")
        for path in sorted(Path(root).rglob("*"))
        if path.is_file()
        and path.suffix in {".py", ".yaml", ".json", ".jsonl"}
        and "ollama" not in path.parts
    }
    files["docs/experiment_plan.md"] = sha256(
        Path("docs/experiment_plan.md").read_bytes()
    ).hexdigest()
    manifest = {
        "reference_commit": check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "sha256": files,
    }
    with (output / "provenance.json").open("x", encoding="utf-8") as stream:
        json.dump(manifest, stream, indent=2)
    for seed in mapping(MATRIX)["seeds"]:
        for condition, day in CONDITIONS.items():
            folder = output / "runs" / f"{condition}-{seed}"
            folder.mkdir(parents=True)
            journal = folder / "replay.jsonl"
            try:
                started = perf_counter()
                hashes = await record(
                    journal,
                    folder / "audit.sqlite3",
                    False,
                    seed=seed,
                    bulletin_day=day,
                )
                elapsed = perf_counter() - started
                assert hashes == [digest(frame) for frame in Replay(journal).frames]
            except Exception as error:
                (folder / "failure.txt").write_text(repr(error), encoding="utf-8")
                raise
            (folder / "run.json").write_text(
                json.dumps({"duration_s": elapsed, "frames": len(hashes)}),
                encoding="utf-8",
            )
            print(f"{condition}/{seed}: {len(hashes)} états", flush=True)
    analyze(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results"))
    asyncio.run(campaign(parser.parse_args().output))
