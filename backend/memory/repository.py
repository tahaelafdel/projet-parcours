import json
import logging
import re
import sqlite3
import unicodedata
from collections import Counter
from math import sqrt
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener

from ..ports import MemoryRepository as MemoryPort

CORPUS = Path(__file__).resolve().parents[2] / "data/corpus/corvale.json"
EMBEDDING_VERSION = "corvale-concepts-v1"
LAYERS = ("travail", "episode", "synthese", "document", "relation")
CONCEPTS = (
    ("proximite", "contacts", "rapproches", "rencontres"),
    ("puits", "eau", "rumeur", "accusent"),
    ("boutique", "boutiques", "commercants", "commerce"),
    ("aide", "indemnite", "compensation"),
    ("ancienne", "anterieure", "archives", "souvenir"),
    ("prudence", "espacer", "hygiene", "precautions"),
)
TERMS = {word: group[0] for group in CONCEPTS for word in group}


def words(text):
    normalized = unicodedata.normalize("NFKD", text.casefold())
    return re.findall(
        r"[^\W_]+", "".join(c for c in normalized if not unicodedata.combining(c))
    )


class NeuralEmbedder:
    """Embeddings d'un modèle local servi par llama.cpp (`--embedding`)."""

    def __init__(self, url: str, version: str = "bge-m3-q8_0"):
        self.url = url.rstrip("/")
        self.version = version

    def embed(self, texts):
        request = Request(
            self.url + "/v1/embeddings",
            json.dumps({"input": list(texts)}).encode(),
            {"Content-Type": "application/json"},
        )
        with build_opener(ProxyHandler({})).open(request, timeout=10) as reply:
            data = sorted(json.load(reply)["data"], key=lambda item: item["index"])
        vectors = []
        for item in data:
            vector = item["embedding"]
            norm = sqrt(sum(value * value for value in vector)) or 1
            vectors.append([value / norm for value in vector])
        return vectors


_EMBEDDER = None


def configure_embeddings(embedder):
    """Active (ou désactive avec None) les embeddings neuronaux pour la recherche."""
    global _EMBEDDER
    _EMBEDDER = embedder


def embedder():
    return _EMBEDDER


# Les similarités BGE-M3 dépendent beaucoup de la longueur de la requête (0,2 à 0,6
# pour une même pertinence). Le score neuronal est donc relatif aux candidats
# autorisés : 0 à la moyenne, 1 au meilleur. Il est combiné au vecteur de
# concepts, qui porte les associations propres à Corvale (eau et puits, etc.).
NEURAL_WEIGHT = 0.5


def embed(text):
    vector = Counter(TERMS.get(word, word) for word in words(text))
    norm = sqrt(sum(value * value for value in vector.values())) or 1
    return {key: value / norm for key, value in vector.items()}


class MemoryRepository(MemoryPort):
    def __init__(self, path: Path, run: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.run = run
        self.db = sqlite3.connect(path)
        try:
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS memory (
                    id INTEGER PRIMARY KEY, run TEXT NOT NULL, owner TEXT, layer TEXT NOT NULL,
                    source_event_id TEXT NOT NULL, source TEXT NOT NULL, created_sim_at INTEGER NOT NULL,
                    available_from INTEGER NOT NULL, received_sim_at INTEGER, version TEXT NOT NULL,
                    reliability REAL NOT NULL, title TEXT NOT NULL, text TEXT NOT NULL,
                    provenance TEXT NOT NULL, vector TEXT NOT NULL,
                    UNIQUE(run, owner, layer, source_event_id)
                );
                CREATE INDEX IF NOT EXISTS memory_scope ON memory(run, owner, available_from);
                CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(text, tokenize='unicode61 remove_diacritics 2');
                CREATE TABLE IF NOT EXISTS memory_vectors (
                    id INTEGER NOT NULL, model TEXT NOT NULL, vector TEXT NOT NULL,
                    PRIMARY KEY (id, model)
                );
            """)
        except BaseException:
            self.db.close()
            raise
        self.db.row_factory = sqlite3.Row

    def close(self):
        self.db.close()

    def add(
        self,
        *,
        owner,
        layer,
        event,
        source,
        created,
        available,
        received,
        title,
        text,
        reliability,
        version="1.0.0",
        provenance=(),
    ):
        if layer not in LAYERS or available < created or not 0 <= reliability <= 1:
            raise ValueError("Métadonnées de mémoire invalides")
        if owner is not None and (
            received is None or not created <= received <= available
        ):
            raise ValueError("Réception privée absente ou incohérente")
        with self.db:
            cursor = self.db.execute(
                """INSERT INTO memory VALUES (NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    self.run,
                    owner,
                    layer,
                    event,
                    source,
                    created,
                    available,
                    received,
                    version,
                    reliability,
                    title,
                    text,
                    json.dumps(provenance),
                    json.dumps(embed(title + " " + text)),
                ),
            )
            self.db.execute(
                "INSERT INTO memory_fts(rowid,text) VALUES (?,?)",
                (cursor.lastrowid, title + " " + text),
            )
            return cursor.lastrowid

    def seed_corpus(self):
        corpus = json.loads(CORPUS.read_bytes())
        for d in corpus["documents"]:
            self.add(
                owner=None,
                layer="document",
                event="corpus:" + d["id"],
                source=d["source"],
                created=d["hour"],
                available=d["hour"],
                received=None,
                title=d["title"],
                text=d["text"],
                reliability=d["trust"],
                version=corpus["version"],
            )

    def visible(self, agent_id, through_tick, layers=LAYERS):
        marks = ",".join("?" for _ in layers)
        return self.db.execute(
            f"""SELECT * FROM memory WHERE run=? AND available_from<=? AND
            ((owner IS NULL AND layer='document') OR (owner=? AND received_sim_at<=?))
            AND (layer!='travail' OR available_from=?)
            AND layer IN ({marks}) ORDER BY available_from DESC,id DESC""",
            (self.run, through_tick, agent_id, through_tick, through_tick, *layers),
        ).fetchall()

    def search(self, agent_id, query, *, through_tick, limit=3, layers=LAYERS):
        candidates = self.visible(agent_id, through_tick, layers)
        terms = sorted(set(words(query)))
        if not candidates or not terms:
            return []
        # FTS et similarité ne lisent que les lignes autorisées.
        self.db.execute(
            "CREATE TEMP TABLE IF NOT EXISTS allowed_memory(id INTEGER PRIMARY KEY)"
        )
        self.db.execute("DELETE FROM allowed_memory")
        self.db.executemany(
            "INSERT INTO allowed_memory VALUES (?)", [(r["id"],) for r in candidates]
        )
        expression = " OR ".join(f'"{term}"' for term in terms)
        lexical = {
            row[0]
            for row in self.db.execute(
                "SELECT m.id FROM allowed_memory m JOIN memory_fts f ON f.rowid=m.id WHERE f.text MATCH ?",
                (expression,),
            )
        }
        neural = self._neural_scores(query, candidates)
        q = embed(query)
        scored = []
        for row in candidates:
            semantic = sum(
                q.get(k, 0) * v for k, v in json.loads(row["vector"]).items()
            )
            if neural is not None:
                semantic = (1 - NEURAL_WEIGHT) * semantic + NEURAL_WEIGHT * neural[
                    row["id"]
                ]
            match = row["id"] in lexical
            if match or semantic:
                recent = 1 / (1 + (through_tick - row["available_from"]) / 24)
                score = (
                    0.40 * match
                    + 0.45 * semantic
                    + 0.10 * row["reliability"]
                    + 0.05 * recent
                )
                scored.append((score, row["id"], row))
        return [self.public(row) for _, _, row in sorted(scored, reverse=True)[:limit]]

    def _neural_scores(self, query, candidates):
        """Similarité neuronale des candidats autorisés, ou None sans modèle."""
        model = embedder()
        if model is None:
            return None
        try:
            known = {
                row[0]: json.loads(row[1])
                for row in self.db.execute(
                    "SELECT m.id, v.vector FROM allowed_memory m JOIN memory_vectors v "
                    "ON v.id = m.id AND v.model = ?",
                    (model.version,),
                )
            }
            missing = [row for row in candidates if row["id"] not in known]
            if missing:
                vectors = model.embed(r["title"] + " " + r["text"] for r in missing)
                with self.db:
                    self.db.executemany(
                        "INSERT OR REPLACE INTO memory_vectors VALUES (?,?,?)",
                        [
                            (row["id"], model.version, json.dumps(vector))
                            for row, vector in zip(missing, vectors, strict=True)
                        ],
                    )
                known.update(
                    (row["id"], vector)
                    for row, vector in zip(missing, vectors, strict=True)
                )
            query_vector = model.embed([query])[0]
        except (OSError, ValueError, KeyError) as error:
            logging.warning("Embeddings indisponibles, repli lexical : %s", error)
            return None
        cosines = {
            row["id"]: sum(a * b for a, b in zip(query_vector, known[row["id"]]))
            for row in candidates
        }
        mean = sum(cosines.values()) / len(cosines)
        best = max(cosines.values())
        spread = best - mean
        return {
            key: max(0.0, (value - mean) / spread) if spread > 1e-6 else 0.0
            for key, value in cosines.items()
        }

    def retrieve(self, agent_id: str, query: str, *, through_tick: int) -> list[str]:
        return [
            r["text"] for r in self.search(agent_id, query, through_tick=through_tick)
        ]

    @staticmethod
    def public(row):
        return {
            key: row[key]
            for key in (
                "id",
                "source_event_id",
                "source",
                "title",
                "text",
                "created_sim_at",
                "available_from",
                "received_sim_at",
                "version",
                "reliability",
                "layer",
            )
        } | {"tick": row["available_from"], "provenance": json.loads(row["provenance"])}
