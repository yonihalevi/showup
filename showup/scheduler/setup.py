"""Scheduler setup: create the APScheduler instance and register sync jobs.

Uses an in-memory job store (no Redis dependency until Stage 15).
The scheduler is a module-level singleton — the FastAPI lifespan imports and
starts it.
"""

from apscheduler import AsyncScheduler
from apscheduler.triggers.interval import IntervalTrigger

from showup.scheduler.jobs import sync_user_connector

# Module-level singleton — started/stopped by the FastAPI lifespan.
scheduler = AsyncScheduler()

SYNC_INTERVAL_SECONDS = 15 * 60  # 15 minutes


async def register_sync_jobs(
    user_id: str,
    connector_types: list[str],
    scenario: str = "",
) -> None:
    """Register a 15-minute sync job for each connector type for *user_id*.

    Called at user onboarding (or on startup to re-register existing users).
    *scenario* is forwarded to fake connectors; ignored by real ones.
    """
    for connector_type in connector_types:
        job_id = f"sync_{user_id}_{connector_type}"
        await scheduler.add_schedule(
            sync_user_connector,
            IntervalTrigger(seconds=SYNC_INTERVAL_SECONDS),
            id=job_id,
            kwargs={"user_id": user_id, "connector_type": connector_type, "scenario": scenario},
            conflict_policy="replace",
        )
