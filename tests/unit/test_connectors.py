"""Connector interface contract and fake connector behaviour tests.

Per-scenario assertions are intentionally avoided — fixture content is
validated in test_fixtures.py. Here we verify that the fake connectors
correctly wrap fixture data into the RawItem shape the graph expects.

Parametrized over all fixture scenarios so new fixtures are covered automatically.

Run with -s to see the per-scenario trace.
"""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from showup.connectors.base import BaseConnector, RawEvent, RawMessage
from showup.connectors.stubs.fake_calendar import FakeCalendarConnector
from showup.connectors.stubs.fake_gmail import FakeGmailConnector

FIXTURES_DIR = Path(__file__).parent.parent / "integration" / "fixtures"
ALL_SCENARIOS = [f.stem for f in sorted(FIXTURES_DIR.glob("*.json"))]
SINCE = datetime(2026, 1, 1, tzinfo=UTC)


def load_fixture(scenario: str) -> dict:
    with open(FIXTURES_DIR / f"{scenario}.json") as f:
        return json.load(f)


# ─── BaseConnector interface contract ────────────────────────────────────────


def test_base_connector__cannot_be_instantiated_directly():
    print("\n[FLOW] BaseConnector is abstract — must be subclassed")
    with pytest.raises(TypeError):
        BaseConnector()  # type: ignore[abstract]
    print("  → TypeError raised as expected ✓")


def test_base_connector__concrete_subclass_must_implement_all_methods():
    print("\n[FLOW] Subclass missing send() and refresh_credentials() raises TypeError")

    class IncompleteConnector(BaseConnector):
        async def fetch(self, since):
            return []

    with pytest.raises(TypeError):
        IncompleteConnector()
    print("  → TypeError raised for incomplete subclass ✓")


# ─── FakeGmailConnector — fetch() wraps messages into RawItems ───────────────


@pytest.mark.anyio
@pytest.mark.parametrize("scenario", ALL_SCENARIOS)
async def test_fake_gmail_connector__fetch__returns_raw_items_matching_fixture_messages(scenario):
    fixture = load_fixture(scenario)
    expected = fixture.get("input_messages", [])

    connector = FakeGmailConnector(scenario)
    items = await connector.fetch(since=SINCE)

    messages = [i for i in items if i.kind == "message"]
    print(f"\n[{scenario}] {len(expected)} fixture message(s) → {len(messages)} RawItem(s)")
    assert len(messages) == len(expected)

    for item, exp in zip(messages, expected):
        assert item.source == "gmail"
        assert item.kind == "message"
        payload = item.payload
        assert isinstance(payload, RawMessage)
        assert payload.external_id == exp["external_id"]
        assert payload.thread_id == exp.get("thread_id")
        assert payload.sender_email == exp["sender_email"]
        assert payload.subject == exp.get("subject")
        assert payload.body_preview == exp["body_preview"]
        assert payload.received_at == datetime.fromisoformat(
            exp["received_at"].replace("Z", "+00:00")
        )
        print(f"  → {payload.external_id}: all fields match fixture ✓")


@pytest.mark.anyio
@pytest.mark.parametrize("scenario", ALL_SCENARIOS)
async def test_fake_gmail_connector__fetch__never_returns_event_items(scenario):
    connector = FakeGmailConnector(scenario)
    items = await connector.fetch(since=SINCE)
    event_items = [i for i in items if i.kind == "event"]
    print(f"\n[{scenario}] event items from Gmail: {event_items}")
    assert event_items == [], "Gmail connector must not produce kind=event items"
    print("  → no event items leaked from Gmail connector ✓")


@pytest.mark.anyio
async def test_fake_gmail_connector__send__records_outbound_payload():
    print("\n[FLOW] send(): outbound payload is recorded for later inspection")
    connector = FakeGmailConnector("needs_reply")
    assert connector.sent == []
    payload = {"recipient": "boss@company.com", "subject": "Re: Q3", "body": "See attached."}
    await connector.send(payload)
    print(f"  → sent count: {len(connector.sent)}")
    print(f"  → payload:    {connector.sent[0]}")
    assert connector.sent == [payload]
    print("  → outbound payload recorded ✓")


# ─── FakeCalendarConnector — fetch() wraps events into RawItems ──────────────


@pytest.mark.anyio
@pytest.mark.parametrize("scenario", ALL_SCENARIOS)
async def test_fake_calendar_connector__fetch__returns_raw_items_matching_fixture_events(scenario):
    fixture = load_fixture(scenario)
    expected = fixture.get("input_events", [])

    connector = FakeCalendarConnector(scenario)
    items = await connector.fetch(since=SINCE)

    events = [i for i in items if i.kind == "event"]
    print(f"\n[{scenario}] {len(expected)} fixture event(s) → {len(events)} RawItem(s)")
    assert len(events) == len(expected)

    for item, exp in zip(events, expected):
        assert item.source == "google_calendar"
        assert item.kind == "event"
        payload = item.payload
        assert isinstance(payload, RawEvent)
        assert payload.external_id == exp["external_id"]
        assert payload.title == exp.get("title")
        assert payload.description == exp.get("description")
        assert payload.start_time == datetime.fromisoformat(
            exp["start_time"].replace("Z", "+00:00")
        )
        assert payload.end_time == datetime.fromisoformat(exp["end_time"].replace("Z", "+00:00"))
        assert payload.attendees == exp.get("attendees", [])
        print(f"  → {payload.external_id}: all fields match fixture ✓")


@pytest.mark.anyio
@pytest.mark.parametrize("scenario", ALL_SCENARIOS)
async def test_fake_calendar_connector__fetch__never_returns_message_items(scenario):
    connector = FakeCalendarConnector(scenario)
    items = await connector.fetch(since=SINCE)
    message_items = [i for i in items if i.kind == "message"]
    print(f"\n[{scenario}] message items from Calendar: {message_items}")
    assert message_items == [], "Calendar connector must not produce kind=message items"
    print("  → no message items leaked from Calendar connector ✓")


# ─── Graph dispatch pattern ──────────────────────────────────────────────────


@pytest.mark.anyio
async def test_graph_dispatch__multiple_connectors__items_routed_by_kind():
    print("\n[FLOW] StructureGraph pattern: collect from all connectors, dispatch by item.kind")
    gmail = FakeGmailConnector("needs_summary")
    calendar = FakeCalendarConnector("needs_summary")

    all_items = []
    for connector in [gmail, calendar]:
        all_items.extend(await connector.fetch(since=SINCE))

    messages = [i for i in all_items if i.kind == "message"]
    events = [i for i in all_items if i.kind == "event"]

    print(f"  → total items:  {len(all_items)}")
    print(f"  → kind=message: {len(messages)} (source={messages[0].source})")
    print(f"  → kind=event:   {len(events)} (source={events[0].source})")

    assert all(i.source == "gmail" for i in messages)
    assert all(i.source == "google_calendar" for i in events)
    print("  → graph routes by kind regardless of which connector produced the item ✓")
