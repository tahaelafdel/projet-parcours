import argparse
from pathlib import Path

import uvicorn

from .app import make_app


def main():
    parser = argparse.ArgumentParser(
        description="Passerelle locale de Corvale pour Godot"
    )
    parser.add_argument(
        "--config", type=Path, default=Path("configs/runs/baseline.yaml")
    )
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--record", type=Path)
    parser.add_argument("--journal", type=Path)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--local-models", action="store_true")
    parser.add_argument("--projection", type=Path)
    parser.add_argument(
        "--memory-db", type=Path, default=Path("results/memory.sqlite3")
    )
    args = parser.parse_args()
    if (args.record or args.journal) and args.replay:
        parser.error("Choisir l'enregistrement ou la lecture")
    uvicorn.run(
        make_app(
            args.config,
            args.record,
            args.replay,
            args.memory_db,
            args.local_models,
            args.projection,
            args.journal,
        ),
        host="127.0.0.1",
        port=args.port,
        ws_max_size=4096,
    )


if __name__ == "__main__":
    main()
