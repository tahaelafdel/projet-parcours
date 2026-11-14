import sqlite3
import unittest
from contextlib import closing
from types import SimpleNamespace

from backend.graphs import Indicators
from backend.simulation.baseline import Event


class M09(unittest.TestCase):
    def test_emergence_and_audit(self):
        for case, start, converts, relay, expected in (
            ("early", 3, 4, True, 1),
            ("weak", 3, 2, True, 0),
            ("late", 6, 4, True, 0),
            ("broadcast", 3, 4, False, 0),
        ):
            with self.subTest(case=case), closing(sqlite3.connect(":memory:")) as db:
                metrics = Indicators(db, case)
                beliefs = dict(
                    cause_presumee="inconnue",
                    gravite_percue="inconnue",
                    geste_preconise="indecis",
                )
                residents = {
                    f"{district}-{i}": {
                        "district": district,
                        "beliefs": beliefs.copy(),
                        "state": "S",
                    }
                    for district in ("haut", "bas")
                    for i in range(5)
                }
                for day in range(9):
                    tick = day * 24
                    if day == start:
                        for agent, resident in residents.items():
                            if int(agent[-1]) >= converts:
                                continue
                            sender = "agent-relai" if relay else "institution:bulletin"
                            metrics.record(
                                Event(
                                    tick - 1,
                                    "message",
                                    agent,
                                    {"source": "msg", "sender": sender},
                                ),
                                None,
                            )
                            changes = dict(
                                cause_presumee="puits",
                                gravite_percue="moderee",
                                geste_preconise="reduire",
                            )
                            resident["beliefs"].update(changes)
                            metrics.record(
                                Event(
                                    tick - 1,
                                    "belief",
                                    agent,
                                    {"source": "msg", "changes": changes},
                                ),
                                SimpleNamespace(**resident),
                            )
                    point = metrics.point(tick, residents, "contact_rapproche", 0)
                self.assertEqual(point["emergence"], expected)
                self.assertEqual(point["emergence_day"], 5 if expected else None)
                self.assertEqual(point["accuracy"], 0)
                self.assertAlmostEqual(point["consensus"], converts / 5)
                self.assertEqual(metrics.information.number_of_edges(), 2 * converts)
                linked = db.execute(
                    "SELECT COUNT(*) FROM graph_events WHERE kind='belief' AND json_extract(payload,'$.receipt_id') IS NOT NULL"
                ).fetchone()[0]
                self.assertEqual(linked, 2 * converts)
                self.assertEqual(
                    db.execute("SELECT MAX(through_id) FROM metric_lineage").fetchone()[
                        0
                    ],
                    4 * converts,
                )
