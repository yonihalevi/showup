"""Real Gmail connector — reads messages from a Gmail account via the Gmail API.

Uses OAuth2 credentials (client_id + client_secret + refresh_token) sourced
from environment variables. Tokens are refreshed silently before each sync;
no browser interaction is needed after the initial `scripts/gmail_auth.py` run.

Delta sync strategy: convert `since: datetime` to a Gmail `after:YYYY/MM/DD`
query. Simpler than historyId; duplicates at day boundaries are harmless because
sync_runner uses ON CONFLICT DO NOTHING.

First sync (since == epoch): fetches the last 30 days to avoid pulling all history.
"""

import asyncio
import base64
import email as email_lib
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from showup.connectors.base import BaseConnector, RawItem, RawMessage

_EPOCH = datetime(1970, 1, 2, tzinfo=UTC)  # sentinel: "no prior sync"
_FIRST_SYNC_LOOKBACK_DAYS = 30


@dataclass
class GmailCredentials:
    client_id: str
    client_secret: str
    refresh_token: str


class GmailConnector(BaseConnector):
    """Fetches messages from a single Gmail account.

    connector_type distinguishes accounts: 'gmail_personal', 'gmail_work', etc.
    Each account gets its own sync_state cursor row.
    """

    def __init__(self, connector_type: str, credentials: GmailCredentials) -> None:
        self._connector_type = connector_type
        self._credentials = credentials

    @property
    def connector_type(self) -> str:
        return self._connector_type

    # ─── Public interface ─────────────────────────────────────────────────────

    async def fetch(self, since: datetime) -> list[RawItem]:
        """Fetch messages received after *since* and return as RawItems."""
        return await asyncio.to_thread(self._fetch_sync, since)

    async def send(self, payload: dict) -> None:
        raise NotImplementedError("Gmail send not implemented until Stage 10")

    async def refresh_credentials(self) -> None:
        await asyncio.to_thread(self._refresh_sync)

    # ─── Sync helpers (run in thread pool) ───────────────────────────────────

    def _build_service(self):
        creds = Credentials(
            token=None,
            refresh_token=self._credentials.refresh_token,
            client_id=self._credentials.client_id,
            client_secret=self._credentials.client_secret,
            token_uri="https://oauth2.googleapis.com/token",
            scopes=["https://www.googleapis.com/auth/gmail.readonly"],
        )
        creds.refresh(Request())
        return build("gmail", "v1", credentials=creds, cache_discovery=False)

    def _fetch_sync(self, since: datetime) -> list[RawItem]:
        service = self._build_service()

        # First sync: don't pull entire history
        effective_since = since
        if since <= _EPOCH:
            effective_since = datetime.now(UTC) - timedelta(days=_FIRST_SYNC_LOOKBACK_DAYS)

        date_str = effective_since.strftime("%Y/%m/%d")
        query = f"after:{date_str}"

        message_ids = self._list_message_ids(service, query)
        items: list[RawItem] = []
        for msg_id in message_ids:
            raw = self._get_message(service, msg_id)
            if raw:
                items.append(raw)
        return items

    def _refresh_sync(self) -> None:
        creds = Credentials(
            token=None,
            refresh_token=self._credentials.refresh_token,
            client_id=self._credentials.client_id,
            client_secret=self._credentials.client_secret,
            token_uri="https://oauth2.googleapis.com/token",
        )
        creds.refresh(Request())

    def _list_message_ids(self, service, query: str) -> list[str]:
        """Page through users.messages.list and collect all message IDs."""
        ids: list[str] = []
        page_token = None
        while True:
            kwargs: dict = {"userId": "me", "q": query, "maxResults": 500}
            if page_token:
                kwargs["pageToken"] = page_token
            resp = service.users().messages().list(**kwargs).execute()
            for m in resp.get("messages", []):
                ids.append(m["id"])
            page_token = resp.get("nextPageToken")
            if not page_token:
                break
        return ids

    def _get_message(self, service, msg_id: str) -> RawItem | None:
        """Fetch a single message and convert to RawItem."""
        msg = (
            service.users()
            .messages()
            .get(
                userId="me",
                id=msg_id,
                format="metadata",
                metadataHeaders=["From", "Subject", "Date"],
            )
            .execute()
        )

        headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
        sender_email = _extract_email(headers.get("from", ""))
        if not sender_email:
            return None

        subject = headers.get("subject")
        snippet = msg.get("snippet", "")
        # snippet is HTML-escaped; unescape common entities
        body_preview = _unescape(snippet)[:500]

        internal_date_ms = int(msg.get("internalDate", 0))
        received_at = datetime.fromtimestamp(internal_date_ms / 1000, tz=UTC)

        return RawItem(
            source=self._connector_type,
            kind="message",
            payload=RawMessage(
                external_id=msg_id,
                thread_id=msg.get("threadId"),
                sender_email=sender_email,
                subject=subject,
                body_preview=body_preview,
                received_at=received_at,
            ),
        )


# ─── Helpers ─────────────────────────────────────────────────────────────────


def _extract_email(from_header: str) -> str:
    """Extract bare email from 'Display Name <email@example.com>' or 'email@example.com'."""
    parsed = email_lib.utils.parseaddr(from_header)
    return parsed[1].lower().strip()


def _unescape(text: str) -> str:
    """Unescape HTML entities that Gmail includes in snippets."""
    return (
        text.replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
        .replace("&#39;", "'")
    )
