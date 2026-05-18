"""Add unique constraints required for idempotent upserts

Revision ID: 002
Revises: 001
Create Date: 2026-03-31

"""

from collections.abc import Sequence

from alembic import op

revision: str = "002"
down_revision: str | None = "001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # messages: prevent duplicate ingestion on re-sync
    op.create_unique_constraint(
        "uq_messages_user_connector_external",
        "messages",
        ["user_id", "connector_type", "external_id"],
    )
    # events: same idempotency guarantee
    op.create_unique_constraint(
        "uq_events_user_connector_external",
        "events",
        ["user_id", "connector_type", "external_id"],
    )
    # sync_state: one cursor row per (user, connector)
    op.create_unique_constraint(
        "uq_sync_state_user_connector",
        "sync_state",
        ["user_id", "connector_type"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_sync_state_user_connector", "sync_state")
    op.drop_constraint("uq_events_user_connector_external", "events")
    op.drop_constraint("uq_messages_user_connector_external", "messages")
