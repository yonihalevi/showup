from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

# ─── Raw payload types ───────────────────────────────────────────────────────
# One dataclass per distinct data shape a connector can produce.
# Add new ones here when new source types are introduced (Notion, Jira, GitHub…).


@dataclass
class RawMessage:
    external_id: str
    thread_id: str | None
    sender_email: str
    subject: str | None
    body_preview: str
    received_at: datetime


@dataclass
class RawEvent:
    external_id: str
    title: str | None
    description: str | None
    start_time: datetime
    end_time: datetime
    attendees: list[str]


# Extend this union as new payload types are added.
RawPayload = RawMessage | RawEvent

# Known item kinds — extend the Literal when new source types ship.
RawItemKind = Literal["message", "event", "task", "document", "pr", "issue"]


@dataclass
class RawItem:
    """A single unit of data from any connector.

    The graph dispatches on *kind* — it never inspects the connector type.
    Adding a new source (Notion, Jira, GitHub) means adding a new RawPayload
    subtype and a new RawItemKind value; the connector interface stays unchanged.
    """

    source: str  # connector name: "gmail", "google_calendar", "notion", …
    kind: RawItemKind  # payload discriminator: "message", "event", "task", …
    payload: RawPayload


# ─── Connector interface ─────────────────────────────────────────────────────


class BaseConnector(ABC):
    """Unified interface for all data source connectors.

    Every connector returns a flat list of RawItems from *fetch()*.
    The graph iterates items and routes by item.kind — it does not care
    which connector produced them.
    """

    @property
    @abstractmethod
    def connector_type(self) -> str:
        """Machine-readable connector name, e.g. 'gmail', 'google_calendar'."""

    @abstractmethod
    async def fetch(self, since: datetime) -> list[RawItem]:
        """Fetch all items (messages, events, tasks, …) updated since *since*."""

    @abstractmethod
    async def send(self, payload: dict) -> None:
        """Send an outbound action (reply, comment, task creation, …)."""

    @abstractmethod
    async def refresh_credentials(self) -> None:
        """Re-fetch / rotate OAuth tokens or API keys."""
