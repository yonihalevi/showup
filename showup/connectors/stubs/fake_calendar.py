import json
from datetime import datetime
from pathlib import Path

from showup.connectors.base import BaseConnector, RawEvent, RawItem

_DEFAULT_FIXTURES_DIR = (
    Path(__file__).parent.parent.parent.parent / "tests" / "integration" / "fixtures"
)


class FakeCalendarConnector(BaseConnector):
    """Returns RawItem(kind='event') records from a fixture JSON file."""

    def __init__(self, scenario: str, fixtures_dir: Path | None = None) -> None:
        self.scenario = scenario
        fixtures_dir = fixtures_dir or _DEFAULT_FIXTURES_DIR
        fixture_path = fixtures_dir / f"{scenario}.json"
        with open(fixture_path) as f:
            self._fixture: dict = json.load(f)

    @property
    def connector_type(self) -> str:
        return "google_calendar"

    async def fetch(self, since: datetime) -> list[RawItem]:
        return [
            RawItem(
                source="google_calendar",
                kind="event",
                payload=RawEvent(
                    external_id=evt["external_id"],
                    title=evt.get("title"),
                    description=evt.get("description"),
                    start_time=datetime.fromisoformat(evt["start_time"].replace("Z", "+00:00")),
                    end_time=datetime.fromisoformat(evt["end_time"].replace("Z", "+00:00")),
                    attendees=evt.get("attendees", []),
                ),
            )
            for evt in self._fixture.get("input_events", [])
        ]

    async def send(self, payload: dict) -> None:
        pass

    async def refresh_credentials(self) -> None:
        pass
