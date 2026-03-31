"""Initial schema — all core tables + pgvector + RLS

Revision ID: 001
Revises:
Create Date: 2026-03-31

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ------------------------------------------------------------------
    # pgvector extension — must exist before topic_embeddings table
    # ------------------------------------------------------------------
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # ------------------------------------------------------------------
    # users
    # ------------------------------------------------------------------
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("display_name", sa.String(255)),
        sa.Column("settings", postgresql.JSONB(), nullable=False, server_default="{}"),
    )

    # ------------------------------------------------------------------
    # connector_credentials
    # ------------------------------------------------------------------
    op.create_table(
        "connector_credentials",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("connector_type", sa.String(50), nullable=False),
        sa.Column("encrypted_credentials", sa.Text(), nullable=False),
    )
    op.execute("ALTER TABLE connector_credentials ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY user_isolation ON connector_credentials
            USING (user_id = current_setting('app.current_user_id')::uuid)
        """
    )

    # ------------------------------------------------------------------
    # sync_state
    # ------------------------------------------------------------------
    op.create_table(
        "sync_state",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("connector_type", sa.String(50), nullable=False),
        sa.Column("cursor", sa.Text()),
    )
    op.execute("ALTER TABLE sync_state ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY user_isolation ON sync_state
            USING (user_id = current_setting('app.current_user_id')::uuid)
        """
    )

    # ------------------------------------------------------------------
    # messages
    # ------------------------------------------------------------------
    op.create_table(
        "messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("connector_type", sa.String(50), nullable=False),
        sa.Column("external_id", sa.String(255), nullable=False),
        sa.Column("thread_id", sa.String(255), index=True),
        sa.Column("sender_email", sa.String(255), nullable=False),
        sa.Column("subject", sa.Text()),
        sa.Column("body_preview", sa.Text()),
        sa.Column("body_full", sa.Text()),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.execute("ALTER TABLE messages ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY user_isolation ON messages
            USING (user_id = current_setting('app.current_user_id')::uuid)
        """
    )

    # ------------------------------------------------------------------
    # events
    # ------------------------------------------------------------------
    op.create_table(
        "events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("connector_type", sa.String(50), nullable=False),
        sa.Column("external_id", sa.String(255), nullable=False),
        sa.Column("title", sa.Text()),
        sa.Column("description", sa.Text()),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "attendees",
            postgresql.ARRAY(sa.String()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.execute("ALTER TABLE events ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY user_isolation ON events
            USING (user_id = current_setting('app.current_user_id')::uuid)
        """
    )

    # ------------------------------------------------------------------
    # contacts
    # ------------------------------------------------------------------
    op.create_table(
        "contacts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("display_name", sa.String(255)),
        sa.Column("priority_level", sa.SmallInteger(), nullable=False, server_default="3"),
        sa.Column("relationship", sa.String(100)),
        sa.Column("relationship_context", sa.Text()),
        sa.Column("interaction_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_interaction_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.execute("ALTER TABLE contacts ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY user_isolation ON contacts
            USING (user_id = current_setting('app.current_user_id')::uuid)
        """
    )

    # ------------------------------------------------------------------
    # topics
    # ------------------------------------------------------------------
    op.create_table(
        "topics",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("label", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.execute("ALTER TABLE topics ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY user_isolation ON topics
            USING (user_id = current_setting('app.current_user_id')::uuid)
        """
    )

    # ------------------------------------------------------------------
    # message_topics (join table — no RLS, access is via message.user_id)
    # ------------------------------------------------------------------
    op.create_table(
        "message_topics",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("message_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("topic_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.UniqueConstraint("message_id", "topic_id"),
    )

    # ------------------------------------------------------------------
    # topic_embeddings — pgvector(1536), ivfflat index
    # ------------------------------------------------------------------
    op.create_table(
        "topic_embeddings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("topic_id", postgresql.UUID(as_uuid=True), nullable=False, unique=True, index=True),
        sa.Column("model", sa.String(100), nullable=False),
    )
    # Add the actual vector column using raw SQL (pgvector type not in SA)
    op.execute("ALTER TABLE topic_embeddings ADD COLUMN embedding vector(1536)")
    op.execute(
        "CREATE INDEX topic_embeddings_ivfflat_idx ON topic_embeddings "
        "USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
    )
    op.execute("ALTER TABLE topic_embeddings ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY user_isolation ON topic_embeddings
            USING (
                topic_id IN (
                    SELECT id FROM topics
                    WHERE user_id = current_setting('app.current_user_id')::uuid
                )
            )
        """
    )

    # ------------------------------------------------------------------
    # topic_state
    # ------------------------------------------------------------------
    op.create_table(
        "topic_state",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("topic_id", postgresql.UUID(as_uuid=True), nullable=False, unique=True, index=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("summary", sa.Text()),
        sa.Column(
            "open_items",
            postgresql.ARRAY(sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.execute("ALTER TABLE topic_state ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY user_isolation ON topic_state
            USING (user_id = current_setting('app.current_user_id')::uuid)
        """
    )

    # ------------------------------------------------------------------
    # user_profile (one row per user)
    # ------------------------------------------------------------------
    op.create_table(
        "user_profile",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False, unique=True, index=True),
        sa.Column("communication_style", sa.String(100)),
        sa.Column("role_description", sa.Text()),
        sa.Column(
            "delegation_patterns", postgresql.JSONB(), nullable=False, server_default="{}"
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.execute("ALTER TABLE user_profile ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY user_isolation ON user_profile
            USING (user_id = current_setting('app.current_user_id')::uuid)
        """
    )

    # ------------------------------------------------------------------
    # actions
    # ------------------------------------------------------------------
    op.create_table(
        "actions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("source_type", sa.String(50), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("urgency_score", sa.SmallInteger(), nullable=False, server_default="5"),
        sa.Column("status", sa.String(50), nullable=False, server_default="proposed"),
        sa.Column(
            "proposed_payload", postgresql.JSONB(), nullable=False, server_default="{}"
        ),
        sa.Column("final_payload", postgresql.JSONB()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.execute("ALTER TABLE actions ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY user_isolation ON actions
            USING (user_id = current_setting('app.current_user_id')::uuid)
        """
    )

    # ------------------------------------------------------------------
    # audit_log (insert-only — no UPDATE/DELETE for app role)
    # ------------------------------------------------------------------
    op.create_table(
        "audit_log",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("action_id", postgresql.UUID(as_uuid=True), index=True),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("actor", sa.String(100), nullable=False),
        sa.Column("detail", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.execute("ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY user_isolation ON audit_log
            USING (user_id = current_setting('app.current_user_id')::uuid)
        """
    )
    # Revoke UPDATE and DELETE so the audit log is insert-only for the app role
    op.execute("REVOKE UPDATE, DELETE ON audit_log FROM PUBLIC")


def downgrade() -> None:
    op.drop_table("audit_log")
    op.drop_table("actions")
    op.drop_table("user_profile")
    op.drop_table("topic_state")
    op.drop_table("topic_embeddings")
    op.drop_table("message_topics")
    op.drop_table("topics")
    op.drop_table("contacts")
    op.drop_table("events")
    op.drop_table("messages")
    op.drop_table("sync_state")
    op.drop_table("connector_credentials")
    op.drop_table("users")
    op.execute("DROP EXTENSION IF EXISTS vector")
