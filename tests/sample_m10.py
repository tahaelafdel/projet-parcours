"""Produit une démonstration complète de Corvale, avec Gemma si demandé."""

import argparse
import asyncio
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from backend.api.sample import record
from backend.api.session import Replay
from backend.replay import digest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("database", type=Path)
    parser.add_argument("archive", nargs="?", type=Path)
    parser.add_argument("--hybrid", action="store_true")
    args = parser.parse_args()
    target, database = args.target, args.database
    originals = asyncio.run(record(target, database, args.hybrid))
    replay = Replay(target)
    assert [digest(frame) for frame in replay.frames] == originals
    if args.archive:
        with ZipFile(args.archive, "x", compression=ZIP_DEFLATED) as archive:
            archive.write(target, "Corvale.jsonl")
            archive.write(database, "audit.sqlite3")
        with ZipFile(args.archive) as archive:
            assert archive.testzip() is None
    print(f"M10_OK frames={len(originals)} hash={digest(originals)}")
