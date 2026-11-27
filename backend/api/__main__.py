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
    parser.add_argument(
        "--openjev",
        metavar="MODELE",
        help="Faire décider les habitants par OpenJEV (identifiant du service, port 8791)",
    )
    parser.add_argument(
        "--llm",
        help="Modèle de configs/models/gpu.yaml ; avec --openjev, il rédige raison, croyance, message et lieu, et OpenJEV choisit l'action",
    )
    parser.add_argument(
        "--panel",
        help="Plusieurs modèles à la fois : « gemma3-1b:30,llama3.2-3b:20 » "
        "(part de la population en %%) ; avec --openjev, OpenJEV choisit l'action",
    )
    parser.add_argument(
        "--openjev-agents",
        type=int,
        default=0,
        help="Nombre d'habitants décidés par OpenJEV ou le modèle (0 : tous)",
    )
    parser.add_argument(
        "--embeddings",
        metavar="URL",
        help="Serveur d'embeddings llama.cpp pour la recherche mémoire (ex. BGE-M3)",
    )
    parser.add_argument(
        "--kafka",
        metavar="BOOTSTRAP",
        help="Publier la partie dans Kafka et servir les indicateurs projetés (ex. 127.0.0.1:19092)",
    )
    parser.add_argument("--population", type=int, help="Remplace la population")
    parser.add_argument("--seed", type=int, help="Remplace la graine")
    parser.add_argument("--mode", choices=("sync", "async"), help="Mode temporel")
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
            {"population": args.population, "seed": args.seed, "mode": args.mode},
            {"model": args.openjev, "panel": parse_panel(args.panel)}
            if args.panel and args.openjev
            else {"panel": parse_panel(args.panel)}
            if args.panel
            else {"model": args.openjev, "llm": args.llm, "agents": args.openjev_agents}
            if args.openjev
            else (
                {"llm": args.llm, "agents": args.openjev_agents} if args.llm else None
            ),
            args.embeddings,
            args.kafka,
        ),
        host="127.0.0.1",
        port=args.port,
        ws_max_size=4096,
    )


def parse_panel(text):
    """« gemma3-1b:30,llama3.2-3b:20 » → [("gemma3-1b", 30), ("llama3.2-3b", 20)]."""
    panel = []
    for item in text.split(","):
        name, _, share = item.strip().partition(":")
        if not name or not share.isdigit() or not 0 < int(share) <= 100:
            raise SystemExit(f"--panel : élément invalide « {item} » (modèle:part)")
        panel.append((name, int(share)))
    if sum(share for _, share in panel) > 100 or len(panel) > 3:
        raise SystemExit("--panel : trois modèles au plus, parts totales ≤ 100 %")
    if len({name for name, _ in panel}) != len(panel):
        raise SystemExit("--panel : chaque modèle une seule fois")
    return panel


if __name__ == "__main__":
    main()
