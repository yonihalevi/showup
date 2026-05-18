"""Normalizer: translate raw connector output into DB-ready dataclasses.

RawItem carries the connector's native payload shape. NormalizedMessage and
NormalizedEvent map field-for-field to the messages/events tables so the sync
runner can write them without any further transformation.
"""

from dataclasses import dataclass
from datetime import datetime

from showup.connectors.base import RawEvent, RawItem, RawMessage


@dataclass
class NormalizedMessage:
    user_id: str
    connector_type: str
    external_id: str
    thread_id: str | None
    sender_email: str
    subject: str | None
    body_preview: str
    received_at: datetime


@dataclass
class NormalizedEvent:
    user_id: str
    connector_type: str
    external_id: str
    title: str | None
    description: str | None
    start_time: datetime
    end_time: datetime
    attendees: list[str]


NormalizedItem = NormalizedMessage | NormalizedEvent


def normalize(item: RawItem, user_id: str) -> NormalizedItem:
    """Convert a single RawItem into the corresponding Normalized dataclass.

    *user_id* is passed by the sync runner — connectors are stateless and do
    not know which user they belong to.
    """
    if isinstance(item.payload, RawMessage):
        return NormalizedMessage(
            user_id=user_id,
            connector_type=item.source,
            external_id=item.payload.external_id,
            thread_id=item.payload.thread_id,
            sender_email=item.payload.sender_email,
            subject=item.payload.subject,
            body_preview=item.payload.body_preview,
            received_at=item.payload.received_at,
        )
    if isinstance(item.payload, RawEvent):
        return NormalizedEvent(
            user_id=user_id,
            connector_type=item.source,
            external_id=item.payload.external_id,
            title=item.payload.title,
            description=item.payload.description,
            start_time=item.payload.start_time,
            end_time=item.payload.end_time,
            attendees=item.payload.attendees,
        )
    raise TypeError(f"Unknown payload type: {type(item.payload)}")  # pragma: no cover
