"""Compare la recherche mémoire avec le vecteur de concepts et avec BGE-M3.

Deux jeux de questions : les huit questions annotées de M05 (mots proches des
documents) et huit paraphrases fixées avant la mesure (mots différents).
Pour chaque requête : sources renvoyées (trois au plus), source attendue
retrouvée ou non, source interdite renvoyée ou non, et pertinence de la première.
"""

import argparse
import json
import tempfile
from contextlib import closing
from pathlib import Path

from backend.memory.repository import (
    MemoryRepository,
    NeuralEmbedder,
    configure_embeddings,
)
from experiments.analyze import write_csv

SETS = {
    "annotées": Path("data/corpus/questions.json"),
    "paraphrases": Path("data/corpus/questions_paraphrases.json"),
}


def evaluate(cases):
    rows = []
    with (
        tempfile.TemporaryDirectory() as folder,
        closing(MemoryRepository(Path(folder) / "m.sqlite3", "evaluation")) as repo,
    ):
        repo.seed_corpus()
        repo.add(
            owner="alice",
            layer="episode",
            event="conversation-1",
            source="voisine",
            created=2,
            available=5,
            received=5,
            title="Compensation de boutique",
            text="La voisine parle de compensation pour sa boutique.",
            reliability=0.7,
        )
        for case in cases:
            hits = repo.search(case["agent"], case["query"], through_tick=case["tick"])
            ids = [hit["source_event_id"] for hit in hits]
            expected = set(case["expected"])
            rows.append(
                {
                    "id": case["id"],
                    "returned": " ".join(ids),
                    "expected_found": expected <= set(ids) if expected else None,
                    "top_relevant": (bool(ids) and ids[0] in expected)
                    if expected
                    else None,
                    "forbidden_returned": bool(set(case["forbidden"]) & set(ids)),
                    "future_returned": any(
                        hit["available_from"] > case["tick"] for hit in hits
                    ),
                }
            )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--embeddings", default="http://127.0.0.1:18910")
    parser.add_argument("--output", type=Path, default=Path("results/rag-embeddings"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    table = []
    for backend, model in (
        ("concepts", None),
        ("bge-m3", NeuralEmbedder(args.embeddings)),
    ):
        configure_embeddings(model)
        for name, path in SETS.items():
            cases = json.loads(path.read_bytes())
            rows = evaluate(cases)
            write_csv(args.output / f"{backend}-{name}.csv", rows)
            scored = [r for r in rows if r["expected_found"] is not None]
            table.append(
                {
                    "backend": backend,
                    "set": name,
                    "expected_found": f"{sum(r['expected_found'] for r in scored)}/{len(scored)}",
                    "top_relevant": f"{sum(r['top_relevant'] for r in scored)}/{len(scored)}",
                    "forbidden_returned": sum(r["forbidden_returned"] for r in rows),
                    "future_returned": sum(r["future_returned"] for r in rows),
                }
            )
    configure_embeddings(None)
    write_csv(args.output / "summary.csv", table)
    for row in table:
        print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    main()
