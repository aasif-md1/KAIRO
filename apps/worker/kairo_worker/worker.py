"""KAIRO background worker runner: processes queued scans and runs stage pipelines."""

import asyncio
import logging
import sys
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from kairo_api.database import Base, build_async_engine_kwargs
from kairo_api.models.scan import Scan
from kairo_worker.config import worker_settings
from kairo_worker.pipeline import run_scan_pipeline

logging.basicConfig(
    level=getattr(logging, worker_settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("kairo.worker")

# Shared worker database engine
_worker_db_url, _worker_engine_kwargs = build_async_engine_kwargs(worker_settings.DATABASE_URL)
engine = create_async_engine(_worker_db_url, **_worker_engine_kwargs)
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def run_scan_job(scan_id: str) -> None:
    """Execute a single scan job with isolated session and error boundary."""
    async with AsyncSessionLocal() as session:
        try:
            logger.info("Starting scan job for scan_id=%s", scan_id)
            await run_scan_pipeline(scan_id, session)
            logger.info("Scan job completed for scan_id=%s", scan_id)
        except Exception:
            logger.exception("Failed to execute scan job for scan_id=%s", scan_id)


async def worker_loop(poll_interval: float = 1.0, run_once: bool = False) -> None:
    """Poll database for queued scans and execute them."""
    logger.info("KAIRO Worker loop started (poll_interval=%.1fs, run_once=%s)", poll_interval, run_once)

    while True:
        try:
            async with AsyncSessionLocal() as session:
                stmt = (
                    select(Scan)
                    .where(Scan.status == "queued")
                    .order_by(Scan.created_at.asc())
                    .limit(1)
                )
                res = await session.execute(stmt)
                scan = res.scalar_one_or_none()

                if scan:
                    logger.info("Claimed queued scan %s for project %s", scan.id, scan.project_id)
                    await run_scan_pipeline(scan.id, session)

            if run_once:
                break

            await asyncio.sleep(poll_interval)
        except asyncio.CancelledError:
            logger.info("Worker loop cancelled.")
            break
        except Exception:
            logger.exception("Error in worker polling loop; sleeping before retry.")
            if run_once:
                break
            await asyncio.sleep(poll_interval)


def main() -> None:
    """CLI entrypoint for worker daemon."""
    import argparse

    parser = argparse.ArgumentParser(description="KAIRO Background Audit Worker")
    parser.add_argument("--scan-id", help="Execute a specific scan ID immediately")
    parser.add_argument("--once", action="store_true", help="Process queued scans once and exit")
    parser.add_argument("--poll", type=float, default=worker_settings.POLL_INTERVAL_SECONDS, help="Poll interval")
    args = parser.parse_args()

    if args.scan_id:
        asyncio.run(run_scan_job(args.scan_id))
    else:
        asyncio.run(worker_loop(poll_interval=args.poll, run_once=args.once))


if __name__ == "__main__":
    main()
