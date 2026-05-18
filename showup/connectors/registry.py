"""Connector registry: maps connector_type string → connector class.

The scheduler looks up the right connector class by type when creating a sync
job for a user. Fakes are registered here for the fake-first build; real
connectors will replace or supplement them in later stages.
"""

from showup.connectors.base import BaseConnector
from showup.connectors.stubs.fake_calendar import FakeCalendarConnector
from showup.connectors.stubs.fake_gmail import FakeGmailConnector

# connector_type → class (must be a subclass of BaseConnector)
_REGISTRY: dict[str, type[BaseConnector]] = {
    "gmail": FakeGmailConnector,
    "google_calendar": FakeCalendarConnector,
}


def get_connector_class(connector_type: str) -> type[BaseConnector]:
    """Return the connector class for *connector_type*.

    Raises KeyError for unknown types — callers should validate before calling.
    """
    try:
        return _REGISTRY[connector_type]
    except KeyError:
        raise KeyError(f"Unknown connector type: '{connector_type}'. Known: {list(_REGISTRY)}")


def registered_types() -> list[str]:
    """Return all registered connector type names."""
    return list(_REGISTRY)
