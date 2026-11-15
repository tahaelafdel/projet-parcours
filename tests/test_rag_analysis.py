import unittest

from experiments.analyze_rag import reversal_count


class RagAnalysis(unittest.TestCase):
    def test_counts_changes_between_complete_narratives(self):
        initial = {
            "a": {
                "beliefs": {
                    "cause_presumee": "inconnue",
                    "gravite_percue": "inconnue",
                    "geste_preconise": "indecis",
                }
            }
        }
        events = [
            {
                "kind": "belief",
                "agent": "a",
                "changes": {
                    "cause_presumee": "puits",
                    "gravite_percue": "moderee",
                    "geste_preconise": "reduire",
                },
            },
            {"kind": "belief", "agent": "a", "changes": {"cause_presumee": "inconnue"}},
            {
                "kind": "belief",
                "agent": "a",
                "changes": {"cause_presumee": "contact_rapproche"},
            },
            {
                "kind": "belief",
                "agent": "a",
                "changes": {"cause_presumee": "contact_rapproche"},
            },
        ]
        count, final = reversal_count(initial, events)
        self.assertEqual(count, 1)
        self.assertEqual(final["a"]["cause_presumee"], "contact_rapproche")
