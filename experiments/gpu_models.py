"""Compare les modèles génératifs locaux sur GPU sur les mêmes contextes.

Chaque modèle est servi seul par llama.cpp CUDA (la mémoire vidéo ne permet pas
de tous les charger ensemble), puis reçoit :
- les trois décisions annotées de M07 ;
- les décisions des habitants d'une même simulation à 88 h, après le bulletin,
  avec contexte filtré par le temps et jusqu'à trois souvenirs.
"""

import argparse
import asyncio
import json
import subprocess
import tempfile
import time
from collections import Counter
from pathlib import Path
from statistics import median
from urllib.request import ProxyHandler, build_opener

from backend.agents.chat_model import ChatDecision
from backend.agents.decisions import Action, Context, ROUTINE, current_actions, resolve
from backend.api.app import decision_context
from backend.api.session import Live
from backend.config import load_run, mapping
from backend.simulation.baseline import Baseline, decision_reason
from backend.simulation.world import Scenario
from experiments.analyze import write_csv

CONFIG = Path("configs/models/gpu.yaml")


def wait_ready(port, seconds=180):
    client = build_opener(ProxyHandler({}))
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            with client.open(f"http://127.0.0.1:{port}/health", timeout=2) as reply:
                if json.load(reply).get("status") == "ok":
                    return True
        except OSError:
            pass
        time.sleep(1)
    return False


def vram_used():
    out = subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
        capture_output=True,
        text=True,
    )
    return int(out.stdout.strip().splitlines()[0]) if out.returncode == 0 else None


def town_at(tick, folder):
    sim = Baseline(
        Scenario(
            load_run(Path("configs/runs/baseline.yaml")),
            Path("configs/scenarios/corvale_map.yaml"),
        )
    )
    live = Live(sim, None, folder / "memoire.sqlite3")
    for _ in range(tick):
        live.update(advance=True)
    return live


async def town_decisions(live, provider):
    rows = []
    for agent in sorted(live.sim.world.residents):
        resident = live.sim.world.residents[agent]
        context = decision_context(live, agent)
        allowed = tuple(a for a in ROUTINE.values() if a in current_actions(context))
        rule = ROUTINE[decision_reason(resident)[0]]
        start = time.perf_counter()
        proposal, status = await resolve(provider, context, allowed, context)
        rows.append(
            {
                "agent": agent,
                "status": status,
                "action": proposal.action,
                "rule": rule,
                "ms": (time.perf_counter() - start) * 1000,
                "allowed": [a for a in allowed if a in current_actions(context)],
            }
        )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runner", type=Path, required=True)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("results/gpu-models"))
    parser.add_argument("--only", nargs="*")
    args = parser.parse_args()
    config = mapping(CONFIG)
    args.output.mkdir(parents=True, exist_ok=True)
    summary = []
    with tempfile.TemporaryDirectory() as temp:
        live = town_at(88, Path(temp))
        try:
            for name, model in config["models"].items():
                if args.only and name not in args.only:
                    continue
                port = model["port"]
                log = (args.output / f"{name}.log").open("w", encoding="utf-8")
                server = subprocess.Popen(
                    [
                        str(args.runner),
                        "-m",
                        str(args.models / model["file"]),
                        "-ngl",
                        str(config["gpu_layers"]),
                        "-c",
                        str(config["context"]),
                        "-np",
                        "1",
                        "--host",
                        "127.0.0.1",
                        "--port",
                        str(port),
                    ],
                    stdout=log,
                    stderr=subprocess.STDOUT,
                )
                try:
                    started = time.time()
                    if not wait_ready(port):
                        raise RuntimeError(f"{name} n'a pas démarré")
                    load_s = time.time() - started
                    memory = vram_used()
                    provider = ChatDecision(name, port, model["sha256"])
                    annotated = asyncio.run(_annotated(provider))
                    town = asyncio.run(town_decisions(live, provider))
                finally:
                    server.terminate()
                    server.wait(timeout=30)
                    log.close()
                accepted = [r for r in town if r["status"] == "accepted"]
                row = {
                    "model": name,
                    "load_s": round(load_s, 1),
                    "vram_mib": memory,
                    "annotated_valid": sum(
                        r["status"] == "accepted" for r in annotated
                    ),
                    "annotated_agree": sum(r["matches"] for r in annotated),
                    "town_decisions": len(town),
                    "town_valid": len(accepted),
                    "town_median_ms": round(median(r["ms"] for r in town)),
                    "agree_with_rules": sum(r["action"] == r["rule"] for r in accepted),
                    "actions": json.dumps(
                        dict(Counter(str(r["action"]) for r in accepted)),
                        sort_keys=True,
                    ),
                }
                summary.append(row)
                (args.output / f"{name}.json").write_text(
                    json.dumps(
                        {"summary": row, "annotated": annotated, "town": town},
                        ensure_ascii=False,
                        indent=2,
                        default=str,
                    ),
                    encoding="utf-8",
                )
                print(json.dumps(row, ensure_ascii=False), flush=True)
        finally:
            live.repo.close()
    write_csv(args.output / "summary.csv", summary)


async def _annotated(provider):
    cases = json.loads(Path("configs/scenarios/decisions_m07.json").read_bytes())
    results = []
    for case in cases:
        profile = case["agent"].split("_")[0]
        context = Context(
            case["agent"],
            88,
            88,
            88,
            profile,
            "domicile",
            True,
            True,
            "isoler" if profile == "parent" else "maintenir",
            (case["stimulus"], "Bulletin du dispensaire disponible"),
            (
                "Un bulletin officiel est arrivé à 81 h.",
                "La boutique doit couvrir ses charges."
                if profile == "commercant"
                else "Le parent peut rester chez lui.",
            ),
        )
        allowed = (
            (Action.FOLLOW_ROUTINE, Action.REDUCE_CONTACTS)
            if profile == "commercant"
            else (Action.STAY_HOME, Action.REDUCE_CONTACTS)
        )
        proposal, status = await resolve(provider, context, allowed, context)
        results.append(
            {
                "agent": case["agent"],
                "expected": case["expected"],
                "selected": proposal.action,
                "status": status,
                "matches": status == "accepted" and proposal.action == case["expected"],
            }
        )
    return results


if __name__ == "__main__":
    main()
