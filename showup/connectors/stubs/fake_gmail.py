import json
from datetime import datetime
from pathlib import Path

from showup.connectors.base import BaseConnector, RawItem, RawMessage

_DEFAULT_FIXTURES_DIR = (
    Path(__file__).parent.parent.parent.parent / "tests" / "integration" / "fixtures"
)


class FakeGmailConnector(BaseConnector):
    """Returns RawItem(kind='message') records from a fixture JSON file."""

    def __init__(self, scenario: str, fixtures_dir: Path | None = None) -> None:
        self.scenario = scenario
        fixtures_dir = fixtures_dir or _DEFAULT_FIXTURES_DIR
        fixture_path = fixtures_dir / f"{scenario}.json"
        with open(fixture_path) as f:
            self._fixture: dict = json.load(f)
        # Records outbound payloads so tests can inspect what was sent.
        self.sent: list[dict] = []

    @property
    def connector_type(self) -> str:
        return "gmail"

    async def fetch(self, since: datetime) -> list[RawItem]:
        return [
            RawItem(
                source="gmail",
                kind="message",
                payload=RawMessage(
                    external_id=msg["external_id"],
                    thread_id=msg.get("thread_id"),
                    sender_email=msg["sender_email"],
                    subject=msg.get("subject"),
                    body_preview=msg["body_preview"],
                    received_at=datetime.fromisoformat(msg["received_at"].replace("Z", "+00:00")),
                ),
            )
            for msg in self._fixture.get("input_messages", [])
        ]

    async def send(self, payload: dict) -> None:
        self.sent.append(payload)

    async def refresh_credentials(self) -> None:
        pass
