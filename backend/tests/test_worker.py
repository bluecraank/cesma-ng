"""The worker loop: queued jobs are picked up quickly, also while a scheduled job runs."""

import asyncio
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.crypto import SecretBox
from app.jobs.worker import ScheduledJob, Worker


class _CountingWorker(Worker):
    """Counts the looks into the job queue instead of running jobs."""

    looks = 0

    async def _start_quick_jobs(self) -> None:
        self.looks += 1

    async def _start_queued_job(self) -> None:
        pass

    async def _schedule_polls(self) -> None:
        pass


async def test_a_slow_scheduled_job_does_not_hold_up_queued_jobs(app, settings) -> None:  # type: ignore[no-untyped-def]
    release = asyncio.Event()
    runs = 0

    async def slow(db: AsyncSession) -> None:  # e.g. polling gateways, discovering switches
        nonlocal runs
        runs += 1
        await release.wait()

    # due at once, and on every later tick again (while it still runs)
    job = ScheduledJob("slow", slow, every=timedelta(seconds=0))
    worker = _CountingWorker(
        settings, app.state.database, SecretBox("test-secret"), lambda *_: None, [job]
    )
    stop = asyncio.Event()
    loop = asyncio.create_task(worker.run(stop))
    await asyncio.sleep(1.6)
    looks = worker.looks
    release.set()
    stop.set()
    await asyncio.wait_for(loop, timeout=5)

    assert runs == 1  # still running on later ticks: not started a second time
    assert looks >= 3  # the queue was checked every half second meanwhile
