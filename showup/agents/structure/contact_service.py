"""Contact service — upsert a contact record for a message sender.

First encounter: creates a new contact (priority_level=3, interaction_count=1).
Subsequent encounters: increments interaction_count + sets last_interaction_at.
"""

import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def upsert_contact(
    session: AsyncSession,
    user_id: str,
    sender_email: str,
    display_name: str | None = None,
) -> uuid.UUID:
    """Return the contact_id for *sender_email*, creating the row if it does not exist.

    Idempotent: multiple calls for the same sender accumulate interaction_count
    rather than creating duplicate rows.
    """
    row = (
        await session.execute(
            text("SELECT id FROM contacts WHERE user_id = :uid AND email = :email LIMIT 1"),
            {"uid": user_id, "email": sender_email},
        )
    ).fetchone()

    if row:
        await session.execute(
            text(
                """
                UPDATE contacts
                   SET interaction_count    = interaction_count + 1,
                       last_interaction_at  = NOW()
                 WHERE id = :id
                """
            ),
            {"id": str(row[0])},
        )
        return row[0]

    contact_id = uuid.uuid4()
    await session.execute(
        text(
            """
            INSERT INTO contacts
                (id, user_id, email, display_name, priority_level, interaction_count)
            VALUES (:id, :uid, :email, :name, 3, 1)
            """
        ),
        {
            "id": str(contact_id),
            "uid": user_id,
            "email": sender_email,
            "name": display_name,
        },
    )
    return contact_id
