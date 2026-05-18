"""Unit tests for the normalizer.

Verifies that raw connector output is faithfully translated to NormalizedMessage
and NormalizedEvent dataclasses — every field checked individually.

Run with -s to see the per-field trace.
"""

from datetime import UTC, datetime

import pytest

from showup.connectors.base import RawEvent, RawItem, RawMessage
from showup.connectors.normalizer import NormalizedEvent, NormalizedMessage, normalize

USER_ID = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"

RECEIVED_AT = datetime(2026, 3, 1, 9, 0, 0, tzinfo=UTC)
START_TIME = datetime(2026, 3, 2, 10, 0, 0, tzinfo=UTC)
END_TIME = datetime(2026, 3, 2, 11, 0, 0, tzinfo=UTC)


# ─── RawMessage → NormalizedMessage ──────────────────────────────────────────


def test_normalize__message__all_fields_mapped():
    print("\n[FLOW] RawMessage → NormalizedMessage: every field must transfer")
    raw = RawItem(
        source="gmail",
        kind="message",
        payload=RawMessage(
            external_id="msg_001",
            thread_id="thread_001",
            sender_email="boss@company.com",
            subject="Q3 budget",
            body_preview="Can you send the numbers?",
            received_at=RECEIVED_AT,
        ),
    )

    result = normalize(raw, user_id=USER_ID)

    assert isinstance(result, NormalizedMessage)
    print("  → type: NormalizedMessage ✓")
    assert result.user_id == USER_ID
    print(f"  → user_id: {result.user_id} ✓")
    assert result.connector_type == "gmail"
    print(f"  → connector_type: {result.connector_type} ✓")
    assert result.external_id == "msg_001"
    print(f"  → external_id: {result.external_id} ✓")
    assert result.thread_id == "thread_001"
    print(f"  → thread_id: {result.thread_id} ✓")
    assert result.sender_email == "boss@company.com"
    print(f"  → sender_email: {result.sender_email} ✓")
    assert result.subject == "Q3 budget"
    print(f"  → subject: {result.subject} ✓")
    assert result.body_preview == "Can you send the numbers?"
    print(f"  → body_preview: {result.body_preview} ✓")
    assert result.received_at == RECEIVED_AT
    print(f"  → received_at: {result.received_at} ✓")


def test_normalize__message__optional_fields_none():
    print("\n[FLOW] RawMessage with null thread_id and subject → NormalizedMessage preserves None")
    raw = RawItem(
        source="gmail",
        kind="message",
        payload=RawMessage(
            external_id="msg_002",
            thread_id=None,
            sender_email="no-reply@newsletter.com",
            subject=None,
            body_preview="FYI.",
            received_at=RECEIVED_AT,
        ),
    )

    result = normalize(raw, user_id=USER_ID)

    assert isinstance(result, NormalizedMessage)
    assert result.thread_id is None
    print("  → thread_id is None ✓")
    assert result.subject is None
    print("  → subject is None ✓")


def test_normalize__message__connector_type_taken_from_source():
    print("\n[FLOW] connector_type is populated from item.source, not hard-coded")
    raw = RawItem(
        source="outlook",
        kind="message",
        payload=RawMessage(
            external_id="msg_003",
            thread_id=None,
            sender_email="x@y.com",
            subject=None,
            body_preview="hi",
            received_at=RECEIVED_AT,
        ),
    )

    result = normalize(raw, user_id=USER_ID)

    assert isinstance(result, NormalizedMessage)
    assert result.connector_type == "outlook"
    print("  → connector_type 'outlook' preserved from source ✓")


# ─── RawEvent → NormalizedEvent ───────────────────────────────────────────────


def test_normalize__event__all_fields_mapped():
    print("\n[FLOW] RawEvent → NormalizedEvent: every field must transfer")
    raw = RawItem(
        source="google_calendar",
        kind="event",
        payload=RawEvent(
            external_id="evt_001",
            title="Quarterly review",
            description="Review Q3 results",
            start_time=START_TIME,
            end_time=END_TIME,
            attendees=["alice@co.com", "bob@co.com"],
        ),
    )

    result = normalize(raw, user_id=USER_ID)

    assert isinstance(result, NormalizedEvent)
    print("  → type: NormalizedEvent ✓")
    assert result.user_id == USER_ID
    print(f"  → user_id: {result.user_id} ✓")
    assert result.connector_type == "google_calendar"
    print(f"  → connector_type: {result.connector_type} ✓")
    assert result.external_id == "evt_001"
    print(f"  → external_id: {result.external_id} ✓")
    assert result.title == "Quarterly review"
    print(f"  → title: {result.title} ✓")
    assert result.description == "Review Q3 results"
    print(f"  → description: {result.description} ✓")
    assert result.start_time == START_TIME
    print(f"  → start_time: {result.start_time} ✓")
    assert result.end_time == END_TIME
    print(f"  → end_time: {result.end_time} ✓")
    assert result.attendees == ["alice@co.com", "bob@co.com"]
    print(f"  → attendees: {result.attendees} ✓")


def test_normalize__event__optional_fields_none():
    print("\n[FLOW] RawEvent with null title and description → NormalizedEvent preserves None")
    raw = RawItem(
        source="google_calendar",
        kind="event",
        payload=RawEvent(
            external_id="evt_002",
            title=None,
            description=None,
            start_time=START_TIME,
            end_time=END_TIME,
            attendees=[],
        ),
    )

    result = normalize(raw, user_id=USER_ID)

    assert isinstance(result, NormalizedEvent)
    assert result.title is None
    print("  → title is None ✓")
    assert result.description is None
    print("  → description is None ✓")
    assert result.attendees == []
    print("  → attendees is empty list ✓")


# ─── Idempotency via fixture-driven parametrize ───────────────────────────────


@pytest.mark.parametrize("call_count", [1, 2, 3])
def test_normalize__message__same_input_produces_identical_output(call_count):
    print(f"\n[FLOW] normalize() call #{call_count} — same RawItem produces identical result")
    raw = RawItem(
        source="gmail",
        kind="message",
        payload=RawMessage(
            external_id="msg_idem",
            thread_id="t1",
            sender_email="x@y.com",
            subject="Hello",
            body_preview="World",
            received_at=RECEIVED_AT,
        ),
    )

    first = normalize(raw, user_id=USER_ID)
    second = normalize(raw, user_id=USER_ID)
    assert first == second
    print("  → normalize() is pure / deterministic ✓")
