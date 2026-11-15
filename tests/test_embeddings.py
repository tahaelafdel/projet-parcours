import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from backend.memory.repository import MemoryRepository, configure_embeddings

ROOT = Path(__file__).resolve().parents[1]


class FakeEmbedder:
    """Vecteurs déterministes : un axe par thème reconnu dans le texte."""

    version = "faux-v1"
    themes = ("eau", "puits", "bulletin", "contacts", "boutique", "argent")

    def __init__(self):
        self.calls = 0

    def embed(self, texts):
        self.calls += 1
        vectors = []
        for text in texts:
            low = text.lower()
            vector = [1.0 if theme in low else 0.0 for theme in self.themes] + [0.1]
            norm = sum(v * v for v in vector) ** 0.5
            vectors.append([v / norm for v in vector])
        return vectors


class BrokenEmbedder:
    version = "panne"

    def embed(self, texts):
        raise OSError("serveur arrêté")


class Embeddings(unittest.TestCase):
    def tearDown(self):
        configure_embeddings(None)

    def repo(self, folder):
        repo = MemoryRepository(Path(folder) / "m.sqlite3", "test")
        repo.seed_corpus()
        return repo

    def test_neural_search_keeps_time_and_access_rules(self):
        fake = FakeEmbedder()
        configure_embeddings(fake)
        cases = json.loads((ROOT / "data/corpus/questions.json").read_bytes())
        with (
            tempfile.TemporaryDirectory() as folder,
            closing(self.repo(folder)) as repo,
        ):
            for case in cases:
                hits = repo.search(
                    case["agent"], case["query"], through_tick=case["tick"]
                )
                ids = {hit["source_event_id"] for hit in hits}
                self.assertFalse(ids & set(case["forbidden"]), case["id"])
                self.assertTrue(all(h["available_from"] <= case["tick"] for h in hits))
            calls = fake.calls
            repo.search("bob", "eau", through_tick=40)
            # Les vecteurs des documents sont mis en cache : un seul appel de plus.
            self.assertEqual(fake.calls, calls + 1)

    def test_unavailable_embeddings_fall_back_to_lexical_search(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            closing(self.repo(folder)) as repo,
        ):
            configure_embeddings(None)
            expected = repo.search(
                "alice", "bulletin contacts rapprochés", through_tick=81
            )
            configure_embeddings(BrokenEmbedder())
            with self.assertLogs(level="WARNING"):
                hits = repo.search(
                    "alice", "bulletin contacts rapprochés", through_tick=81
                )
            self.assertEqual(hits, expected)


if __name__ == "__main__":
    unittest.main()
