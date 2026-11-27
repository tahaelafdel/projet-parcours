"""Graphes et filiation des indicateurs de la session Corvale."""

import json
from collections import Counter
from statistics import median

import networkx as nx


def narrative(beliefs):
    result = tuple(
        beliefs[k] for k in ("cause_presumee", "gravite_percue", "geste_preconise")
    )
    return None if any(value in {"inconnue", "indecis"} for value in result) else result


# Actions comptées comme précautions (les quatre dernières : scénario étendu).
PROTECTIVE = {"reduire", "isoler", "rentrer", "distance", "tester", "masque"}


class Indicators:
    def __init__(self, db, run_id):
        self.db, self.run_id = db, run_id
        db.executescript("""
            CREATE TABLE IF NOT EXISTS graph_events (
                run_id TEXT, id INTEGER, kind TEXT, tick INTEGER, agent TEXT, payload TEXT,
                PRIMARY KEY(run_id,id)
            );
            CREATE TABLE IF NOT EXISTS metric_lineage (
                run_id TEXT, tick INTEGER, through_id INTEGER,
                PRIMARY KEY(run_id,tick)
            );
        """)
        self.physical = nx.MultiGraph()
        self.information = nx.MultiDiGraph()
        self.seq = 0
        self.receipts = {}
        self.adoptions = {}
        self.days = {}
        self.emergence = None
        self.peak = 0
        self.decisions = self.precautions = 0
        self.bulletins = {}
        self.belief_sources = {}
        self.delays = {}
        self.previous_consensus = 0
        self.previous_seq = 0
        self.recent_exchanges = []

    def record(self, event, resident):
        kind = event.kind
        if kind not in {"contact", "message", "belief", "decision", "health"}:
            return
        self.seq += 1
        key = event.agent_id
        payload = dict(event.payload)
        if kind == "contact":
            self.physical.add_edge(
                key, payload["with"], key=self.seq, tick=event.tick, **payload
            )
        elif kind == "message":
            sender = payload.get("sender", "institution:" + payload["source"])
            self.information.add_edge(
                sender, key, key=self.seq, received_tick=event.tick, **payload
            )
            self.receipts[key, payload["source"]] = (self.seq, sender, event.tick)
            if payload.get("claim") == "contact_rapproche" and sender.startswith(
                "institution:"
            ):
                self.bulletins.setdefault(key, (self.seq, event.tick))
        elif kind == "belief":
            adopted = narrative(resident.beliefs)
            if self.adoptions.get(key, (None,))[0] != adopted:
                self.adoptions.pop(key, None)
            receipt = self.receipts.get((key, payload["source"]))
            if receipt:
                receipt_id, sender, tick = receipt
                payload["receipt_id"] = receipt_id
                if "cause_presumee" in payload["changes"]:
                    self.belief_sources[key] = receipt_id
                if (
                    sender in self.information
                    and not sender.startswith("institution:")
                    and tick <= event.tick
                ):
                    self.adoptions[key] = (adopted, self.seq, receipt_id)
        elif kind == "decision":
            self.decisions += 1
            self.precautions += payload["action"] in PROTECTIVE
            origin = self.bulletins.get(key)
            if (
                origin
                and payload.get("rule_source") == "belief"
                and origin[0] == self.belief_sources.get(key)
            ):
                payload["receipt_id"] = origin[0]
                if (
                    payload.get("previous_action") != payload["action"]
                    and 0 <= event.tick - origin[1] < 72
                ):
                    self.delays.setdefault(key, event.tick - origin[1])
        self.db.execute(
            "INSERT INTO graph_events VALUES (?,?,?,?,?,?)",
            (self.run_id, self.seq, kind, event.tick, key, json.dumps(payload)),
        )

    def point(self, tick, residents, truth, infected):
        if self.seq == 0 and tick == 0:
            self.physical.add_nodes_from(residents)
            self.information.add_nodes_from(residents)
            self.db.execute(
                "INSERT OR IGNORE INTO graph_events VALUES (?,?,?,?,?,?)",
                (
                    self.run_id,
                    0,
                    "initial",
                    0,
                    None,
                    json.dumps({"truth": truth, "residents": residents}),
                ),
            )
        counts = Counter(narrative(r["beliefs"]) for r in residents.values())
        counts.pop(None, None)
        leaders = counts.most_common(2)
        dominant = (
            leaders[0][0]
            if leaders and (len(leaders) == 1 or leaders[0][1] != leaders[1][1])
            else None
        )
        total = len(residents)
        consensus = leaders[0][1] / total if leaders else 0
        districts = {r["district"] for r in residents.values()}
        shares = (
            {
                district: sum(
                    narrative(r["beliefs"]) == dominant
                    for r in residents.values()
                    if r["district"] == district
                )
                / sum(r["district"] == district for r in residents.values())
                for district in sorted(districts)
            }
            if dominant
            else {}
        )
        if tick % 24 == 0:
            day = tick // 24
            witnesses = {
                r["district"]
                for k, r in residents.items()
                if dominant
                and narrative(r["beliefs"]) == dominant
                and self.adoptions.get(k, (None,))[0] == dominant
            }
            self.days[day] = (
                dominant,
                consensus,
                shares,
                witnesses,
                {k: v / total for k, v in counts.items()},
            )
            if self.emergence is None and 3 <= day <= 7 and dominant:
                window = [self.days.get(d) for d in range(day - 2, day + 1)]
                if (
                    self.days.get(0, (None, None, None, None, {}))[4].get(dominant, 0)
                    < 0.7
                    and all(
                        row
                        and row[0] == dominant
                        and row[1] >= 0.7
                        and min(row[2].values()) >= 0.6
                        for row in window
                    )
                    and window[0][3] == districts
                ):
                    self.emergence = day
        self.peak = max(self.peak, infected)
        if consensus - self.previous_consensus >= 0.15:
            self.recent_exchanges = [
                row[0]
                for row in self.db.execute(
                    """SELECT DISTINCT json_extract(payload,'$.receipt_id') FROM graph_events
                   WHERE run_id=? AND kind='belief' AND id>? AND id<=?
                     AND json_extract(payload,'$.receipt_id') IS NOT NULL ORDER BY 1""",
                    (self.run_id, self.previous_seq, self.seq),
                )
            ]
        if self.seq != self.previous_seq or tick == 0:
            self.previous_consensus = consensus
            self.previous_seq = self.seq
        self.db.execute(
            "INSERT OR REPLACE INTO metric_lineage VALUES (?,?,?)",
            (self.run_id, tick, self.seq),
        )
        self.db.commit()
        return {
            "consensus": consensus,
            "accuracy": sum(
                r["beliefs"]["cause_presumee"] == truth for r in residents.values()
            )
            / total,
            "precautions": self.precautions / self.decisions if self.decisions else 0,
            "district_gap": max(shares.values()) - min(shares.values())
            if shares
            else None,
            "emergence": 1 if self.emergence else (0 if tick >= 168 else None),
            "emergence_day": self.emergence,
            "contacts": self.physical.number_of_edges(),
            "contacts_per_day": self.physical.number_of_edges() * 24 / tick
            if tick
            else None,
            "bulletin_recipients": len(self.bulletins),
            "bulletin_response_median_hours": median(self.delays.values())
            if self.delays
            else None,
            "bulletin_no_response_72h": sum(
                tick - received >= 72 and agent not in self.delays
                for agent, (_, received) in self.bulletins.items()
            ),
            "bulletin_restricted_mean_hours": (
                sum(
                    self.delays.get(agent, 72)
                    for agent, (_, received) in self.bulletins.items()
                    if tick - received >= 72
                )
                / sum(tick - received >= 72 for _, received in self.bulletins.values())
                if any(tick - received >= 72 for _, received in self.bulletins.values())
                else None
            ),
            "recent_consensus_exchange_ids": self.recent_exchanges,
            "contact_components": nx.number_connected_components(self.physical),
            "messages": self.information.number_of_edges(),
            "infectious_peak": self.peak,
            "cumulative_infections": sum(r["state"] != "S" for r in residents.values()),
            "lineage_through": self.seq,
        }
