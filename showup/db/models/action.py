import uuid
from datetime import datetime

from sqlalchemy import DateTime, SmallInteger, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class Action(Base):
    """Proposed and executed actions — written by ContextGraph, approved in SessionGraph."""

    __tablename__ = "actions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    # Source: message_id or topic_id that prompted this action
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)
    source_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # needs_reply | needs_summary | needs_delegation | fyi
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    # 1–10
    urgency_score: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=5)
    # proposed | approved | edited | skipped | executed | failed
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="proposed")
    # LLM-drafted payload: subject, body, recipients, etc.
    proposed_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    # User-edited version (if edited before approval)
    final_payload: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class AuditLog(Base):
    """Insert-only audit trail — every action state change recorded here."""

    __tablename__ = "audit_log"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    action_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    actor: Mapped[str] = mapped_column(String(100), nullable=False)  # "agent" | "user"
    detail: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class UserProfile(Base):
    """Per-user profile inferred from behaviour — one row per user."""

    __tablename__ = "user_profile"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, unique=True, index=True
    )
    # e.g. "formal", "casual"
    communication_style: Mapped[str | None] = mapped_column(String(100))
    # e.g. "Engineering Manager at Acme"
    role_description: Mapped[str | None] = mapped_column(Text)
    # {"Alice": "engineering tasks", "Bob": "design reviews"}
    delegation_patterns: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
