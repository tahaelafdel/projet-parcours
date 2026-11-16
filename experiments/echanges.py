"""B4 : échanges qui précèdent la plus forte variation du consensus dans un run.

Joue un run du bras L (Phi-4 mini autonome, messages rédigés), repère la journée
où le consensus varie le plus, puis remonte, pour chaque changement de croyance
de cette journée, au message reçu qui le précède : auteur, heure et texte.
Le serveur Phi-4 mini doit écouter sur le port de configs/models/gpu.yaml.
"""

import argparse
import asyncio
import json
import sqlite3
import tempfile
from dataclasses import replace
from pathlib import Path

from backend.api.session import Live
from backend.config import load_run
from backend.simulation.baseline import Baseline
from backend.simulation.world import Scenario
from experiments.conformite import groups_for, play


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=4207)
    parser.add_argument("--arm", default="L")
    parser.add_argument("--scenario", default="divisee")
    parser.add_argument(
        "--output", type=Path, default=Path("results/conformite/echanges.json")
    )
    args = parser.parse_args()
    config = replace(
        load_run(Path(f"configs/runs/{args.scenario}.yaml")), seed=args.seed
    )
    sim = Baseline(Scenario(config, Path("configs/scenarios/corvale_map.yaml")))
    with tempfile.TemporaryDirectory() as folder:
        database = Path(folder) / "memoire.sqlite3"
        live = Live(sim, None, database)
        live.paused = False
        groups = groups_for(args.arm, sim)
        for name, (_, agents) in groups.items():
            live.assigned.update(dict.fromkeys(agents, name))
        try:
            asyncio.run(play(live, groups, "sync", args.arm == "L"))
            curve = {p["tick"]: p["consensus"] for p in live.frame["curve"]}
        finally:
            live.repo.close()
        days = {d: curve[d * 24] - curve[(d - 1) * 24] for d in range(1, 15)}
        day = max(days, key=lambda d: abs(days[d]))
        start, end = (day - 1) * 24, day * 24
        db = sqlite3.connect(database)
        rows = db.execute(
            "SELECT id, kind, tick, agent, payload FROM graph_events "
            "WHERE kind IN ('message','belief') ORDER BY id"
        ).fetchall()
        db.close()
    messages = {
        row[0]: (row[2], row[3], json.loads(row[4]))
        for row in rows
        if row[1] == "message"
    }
    chains = []
    for _, kind, tick, agent, raw in rows:
        payload = json.loads(raw)
        if (
            kind != "belief"
            or not start <= tick < end
            or "cause_presumee" not in payload["changes"]
        ):
            continue
        receipt = messages.get(payload.get("receipt_id"))
        chains.append(
            {
                "heure": tick,
                "habitant": agent,
                "nouvelle_cause": payload["changes"]["cause_presumee"],
                "decide_par": "modèle"
                if payload.get("origin") == "modele"
                else "règles",
                "message_recu_a": receipt[0] if receipt else None,
                "auteur": receipt[2].get("sender") if receipt else None,
                "texte": receipt[2].get("text") if receipt else None,
            }
        )
    result = {
        "seed": args.seed,
        "arm": args.arm,
        "scenario": args.scenario,
        "jour": day,
        "variation_consensus": round(days[day], 4),
        "consensus_avant": round(curve[start], 4),
        "consensus_apres": round(curve[end], 4),
        "changements": chains,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(
        json.dumps(
            {k: v for k, v in result.items() if k != "changements"}, ensure_ascii=False
        )
    )
    print(
        "changements",
        len(chains),
        "dont avec message tracé",
        sum(c["texte"] is not None for c in chains),
    )


if __name__ == "__main__":
    main()
