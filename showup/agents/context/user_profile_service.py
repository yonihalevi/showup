"""User profile service — seed and retrieve the user_profile row.

One row per user. Created with null/empty placeholders on first sync;
ContextGraph refines the values in Stage 6.
"""

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass
class UserProfile:
    user_id: str
    communication_style: str | None
    role_description: str | None
    delegation_patterns: dict[str, Any] = field(default_factory=dict)


async def seed_user_profile(session: AsyncSession, user_id: str) -> None:
    """Insert a blank user_profile row if one does not exist yet.

    Idempotent — safe to call on every sync.
    """
    await session.execute(
        text(
            """
            INSERT INTO user_profile (id, user_id, communication_style, role_description, delegation_patterns)
            VALUES (gen_random_uuid(), :uid, NULL, NULL, '{}')
            ON CONFLICT (user_id) DO NOTHING
            """
        ),
        {"uid": user_id},
    )


async def get_user_profile(session: AsyncSession, user_id: str) -> UserProfile | None:
    """Return the user_profile for *user_id*, or None if not yet seeded."""
    row = (
        await session.execute(
            text(
                """
                SELECT user_id, communication_style, role_description, delegation_patterns
                FROM user_profile
                WHERE user_id = :uid
                LIMIT 1
                """
            ),
            {"uid": user_id},
        )
    ).fetchone()
    if not row:
        return None
    return UserProfile(
        user_id=str(row.user_id),
        communication_style=row.communication_style,
        role_description=row.role_description,
        delegation_patterns=dict(row.delegation_patterns) if row.delegation_patterns else {},
    )
