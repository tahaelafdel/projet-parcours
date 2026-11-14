"""Journal de présentation vérifiable, indépendant du moteur d'inférence."""

import hashlib
import json


def canonical(value):
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def apply_packet(previous, packet):
    fields = {
        k: v
        for k, v in packet.items()
        if k not in {"type", "base_revision", "curve_from"}
    }
    if previous is None and packet["type"] == "snapshot":
        return fields
    if (
        previous is None
        or packet["type"] != "delta"
        or packet["base_revision"] != previous["revision"]
    ):
        raise ValueError("Rupture de révision dans le journal")
    if (
        fields["session"] != previous["session"]
        or fields["revision"] != previous["revision"] + 1
    ):
        raise ValueError("Session ou révision incohérente")
    start = packet["curve_from"]
    if not 0 <= start <= len(previous["curve"]):
        raise ValueError("Index de courbe incohérent")
    return (
        previous
        | fields
        | {
            "agents": previous["agents"] | fields["agents"],
            "curve": previous["curve"][:start] + fields["curve"],
        }
    )


def read_journal(rows):
    first = next(rows, None)
    if first is None:
        raise ValueError("Enregistrement vide")
    if "format" not in first and "agents" in first and "curve" in first:
        return [first, *rows]
    if first.get("format") != "corvale-replay-v1":
        raise ValueError("Format de rejeu inconnu")
    previous = None
    frames = []
    chain = digest(first)
    seq = 0
    for row in rows:
        if row.get("type") == "seal":
            if (
                row != {"type": "seal", "frames": len(frames), "chain": chain}
                or next(rows, None) is not None
            ):
                raise ValueError("Sceau de rejeu invalide")
            if not frames or not frames[-1]["finished"]:
                raise ValueError("Run incomplet")
            return frames
        frame = apply_packet(previous, row["packet"])
        for event in row.get("events", []):
            seq += 1
            if event["seq"] != seq or not 0 <= event["tick"] <= frame["tick"]:
                raise ValueError("Ordre ou temps événementiel invalide")
        expected = digest(frame)
        if expected != row["state_sha256"]:
            raise ValueError("Hash d'état ou d'indicateurs différent")
        chain = digest([chain, row])
        frames.append(frame)
        previous = frame
    raise ValueError("Journal interrompu avant le sceau final")


class Journal:
    def __init__(self, stream, metadata):
        self.stream = stream
        header = {"format": "corvale-replay-v1", "metadata": metadata}
        self.chain = digest(header)
        self.frames = 0
        self.seq = 0
        self.write(header)

    def write(self, row):
        self.stream.write(canonical(row) + "\n")
        self.stream.flush()

    def append(self, packet, frame, events=(), inference=()):
        row = {"packet": packet, "state_sha256": digest(frame)}
        if events:
            row["events"] = [
                event | {"seq": self.seq + i} for i, event in enumerate(events, start=1)
            ]
        if inference:
            row["inference"] = inference
        self.write(row)
        self.chain = digest([self.chain, row])
        self.frames += 1
        self.seq += len(events)
        if frame["finished"]:
            self.write({"type": "seal", "frames": self.frames, "chain": self.chain})
