import json
from datetime import UTC, datetime
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


SCHEMA_PATH = Path(__file__).resolve().parents[2] / "schemas"
EVENTS = "fievre.events"
DECISIONS = "fievre.decisions"
METRICS = "fievre.metrics"
INVALID = "fievre.invalid"
TOPICS = (EVENTS, DECISIONS, METRICS, INVALID)
VALIDATOR = Draft202012Validator(
    json.loads((SCHEMA_PATH / "event-v1.json").read_bytes()),
    format_checker=FormatChecker(),
)
VALIDATOR_V2 = Draft202012Validator(
    json.loads((SCHEMA_PATH / "event-v2.json").read_bytes()),
    format_checker=FormatChecker(),
)
VALIDATOR_V3 = Draft202012Validator(
    json.loads((SCHEMA_PATH / "event-v3.json").read_bytes()),
    format_checker=FormatChecker(),
)
INVALID_VALIDATOR = Draft202012Validator(
    json.loads((SCHEMA_PATH / "invalid-v1.json").read_bytes()),
    format_checker=FormatChecker(),
)


def utc() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def encode(value: object) -> str:
    return json.dumps(
        value, ensure_ascii=True, separators=(",", ":"), sort_keys=True, allow_nan=False
    )


def topic(kind: str) -> str:
    return {"decision": DECISIONS, "metric": METRICS}.get(kind, EVENTS)


def validate(event: dict) -> None:
    # v1 : moteur à règles d'origine. v2 : partie en direct (texte des
    # messages, origine des croyances, indicateurs d'émergence).
    # v3 : scénario étendu (actions étendues, événements test et masque).
    {2: VALIDATOR_V2, 3: VALIDATOR_V3}.get(
        event.get("schema_version"), VALIDATOR
    ).validate(event)
    datetime.fromisoformat(event["processed_at"])
    if event["type"] == "decision":
        payload = event["payload"]
        if payload["observed_through"] > event["simulated_at"]:
            raise ValueError("observed_through est postérieur à la décision")
    if event["event_id"] != f"{event['run_id']}:{event['seq']}":
        raise ValueError("event_id doit correspondre à run_id:seq")
