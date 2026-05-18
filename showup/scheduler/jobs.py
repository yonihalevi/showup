"""Scheduler job definitions.

Each job is an async function that APScheduler calls on the configured interval.
Jobs are thin: they open a session, set up RLS, and delegate to run_sync().
"""

import logging

from showup.connectors.registry import get_connector_class
from showup.connectors.sync_runner import run_sync
from showup.db.rls import rls_context
from showup.db.session import AsyncSessionLocal

logger = logging.getLogger(__name__)


async def sync_user_connector(user_id: str, connector_type: str, scenario: str = "") -> None:
    """Fetch new items from *connector_type* for *user_id* and write them to the DB.

    *scenario* is passed through to fake connectors so they load the right
    fixture. Real connectors will ignore it.
    """
    connector_class = get_connector_class(connector_type)
    # Fake connectors accept a scenario kwarg; real ones won't need it.
    try:
        connector = connector_class(scenario)  # type: ignore[call-arg]
    except TypeError:
        connector = connector_class()  # type: ignore[call-arg]

    async with AsyncSessionLocal() as session:
        async with session.begin():
            async with rls_context(session, user_id):
                result = await run_sync(session, user_id, connector)

    logger.info(
        "[sync] user=%s connector=%s messages=%d events=%d",
        user_id,
        result.connector_type,
        result.messages_written,
        result.events_written,
    )
