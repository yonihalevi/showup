"""Schema validation for all integration fixture files.

Parametrized over every .json in tests/integration/fixtures/ — adding or
changing a fixture is automatically picked up without touching this file.

Run with -s to see the per-scenario trace.
"""

import json
from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent.parent / "integration" / "fixtures"
ALL_FIXTURES = sorted(FIXTURES_DIR.glob("*.json"))
SCENARIO_IDS = [f.stem for f in ALL_FIXTURES]

KNOWN_ACTION_CATEGORIES = {"needs_reply", "needs_summary", "needs_delegation", "fyi"}

MESSAGE_REQUIRED_FIELDS = {"external_id", "sender_email", "body_preview", "received_at"}
EVENT_REQUIRED_FIELDS = {"external_id", "start_time", "end_time", "attendees"}
LLM_REQUIRED_FIELDS = {"topic_label", "action_category", "urgency_score"}


def load(fixture_path: Path) -> dict:
    with open(fixture_path) as f:
        return json.load(f)


# ─── Top-level schema ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("fp", ALL_FIXTURES, ids=SCENARIO_IDS)
def test_fixture__top_level_required_fields_present(fp):
    data = load(fp)
    print(f"\n[{fp.stem}] checking top-level fields")
    for field in ("scenario", "input_messages", "input_events", "expected_llm_decisions"):
        assert field in data, f"missing top-level field '{field}'"
        print(f"  → {field}: ✓")
    assert data["scenario"] == fp.stem, "scenario value must match filename"
    print("  → scenario name matches filename ✓")


# ─── input_messages ──────────────────────────────────────────────────────────


@pytest.mark.parametrize("fp", ALL_FIXTURES, ids=SCENARIO_IDS)
def test_fixture__input_messages_have_required_fields(fp):
    messages = load(fp).get("input_messages", [])
    print(f"\n[{fp.stem}] {len(messages)} input_message(s)")
    for msg in messages:
        missing = MESSAGE_REQUIRED_FIELDS - msg.keys()
        assert not missing, f"message {msg.get('external_id', '?')} missing fields: {missing}"
        print(f"  → {msg['external_id']}: {msg['sender_email']} — all required fields present ✓")


@pytest.mark.parametrize("fp", ALL_FIXTURES, ids=SCENARIO_IDS)
def test_fixture__input_messages_have_unique_external_ids(fp):
    messages = load(fp).get("input_messages", [])
    ids = [m["external_id"] for m in messages]
    print(f"\n[{fp.stem}] external_ids: {ids}")
    assert len(ids) == len(set(ids)), f"duplicate external_ids: {ids}"
    print("  → all external_ids unique ✓")


# ─── input_events ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize("fp", ALL_FIXTURES, ids=SCENARIO_IDS)
def test_fixture__input_events_have_required_fields(fp):
    events = load(fp).get("input_events", [])
    print(f"\n[{fp.stem}] {len(events)} input_event(s)")
    for evt in events:
        missing = EVENT_REQUIRED_FIELDS - evt.keys()
        assert not missing, f"event {evt.get('external_id', '?')} missing fields: {missing}"
        print(f"  → {evt['external_id']}: start={evt['start_time']} all required fields present ✓")


# ─── expected_llm_decisions ───────────────────────────────────────────────────


@pytest.mark.parametrize("fp", ALL_FIXTURES, ids=SCENARIO_IDS)
def test_fixture__llm_decisions_have_required_fields(fp):
    decisions = load(fp)["expected_llm_decisions"]
    print(f"\n[{fp.stem}] expected_llm_decisions: {decisions}")
    missing = LLM_REQUIRED_FIELDS - decisions.keys()
    assert not missing, f"missing fields: {missing}"
    print("  → all required LLM decision fields present ✓")


@pytest.mark.parametrize("fp", ALL_FIXTURES, ids=SCENARIO_IDS)
def test_fixture__action_category_is_a_known_value(fp):
    category = load(fp)["expected_llm_decisions"]["action_category"]
    print(f"\n[{fp.stem}] action_category = '{category}'")
    assert category in KNOWN_ACTION_CATEGORIES, (
        f"unknown category '{category}', expected one of {KNOWN_ACTION_CATEGORIES}"
    )
    print("  → recognised action category ✓")


@pytest.mark.parametrize("fp", ALL_FIXTURES, ids=SCENARIO_IDS)
def test_fixture__urgency_score_is_in_valid_range(fp):
    score = load(fp)["expected_llm_decisions"]["urgency_score"]
    print(f"\n[{fp.stem}] urgency_score = {score}")
    assert isinstance(score, int), "urgency_score must be an integer"
    assert 1 <= score <= 10, f"urgency_score {score} out of range 1–10"
    print("  → urgency_score in valid range [1, 10] ✓")
