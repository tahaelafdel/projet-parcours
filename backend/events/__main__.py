"""Administration locale du journal et des flux M03."""

import argparse
import json
import os
import sqlite3
from pathlib import Path

from kafka.errors import KafkaError

from .kafka_io import consume, create_topics, publish
from .store import Store


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--bootstrap", default=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "127.0.0.1:19092")
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init-topics")
    sender = commands.add_parser("publish")
    sender.add_argument("--database", type=Path, required=True)
    sender.add_argument("--follow", action="store_true")
    reader = commands.add_parser("consume")
    reader.add_argument("--database", type=Path, required=True)
    reader.add_argument("--group", required=True)
    reader.add_argument("--seconds", type=float)
    restore = commands.add_parser("restore")
    restore.add_argument("--database", type=Path, required=True)
    restore.add_argument("--run-id", required=True)
    restore.add_argument("--from-start", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "init-topics":
            create_topics(args.bootstrap)
            print("Topics prêts")
            return 0
        with Store(args.database) as store:
            if args.command == "publish":
                result = {"published": publish(store, args.bootstrap, args.follow)}
            elif args.command == "consume":
                result = consume(store, args.bootstrap, args.group, args.seconds)
            else:
                result = store.reconstruct(args.run_id, args.from_start)
        print(json.dumps(result))
    except (ValueError, OSError, sqlite3.Error, KafkaError) as error:
        parser.exit(1, f"{error}\n")
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
