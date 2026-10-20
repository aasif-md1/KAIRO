"""Audit scan pipeline orchestrator: coordinates stages with error boundaries and state transitions."""

import datetime
import json
import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kairo_api.models.scan import Scan, Stage
from kairo_worker.stages.base import StageContext, StageError
from kairo_worker.stages.prepare import PrepareStage
from kairo_worker.stages.static import StaticAnalysisStage
from kairo_worker.stages.logic import LogicReviewStage
from kairo_worker.stages.dynamic import DynamicTestingStage
from kairo_worker.stages.merge import MergeStage
from kairo_worker.stages.report import ReportStage

logger = logging.getLogger("kairo.worker.pipeline")


async def run_scan_pipeline(scan_id: str, db: AsyncSession) -> Scan:
    """Execute the full audit scan pipeline across prepare, static, logic, dynamic, merge, report."""
    stmt = select(Scan).where(Scan.id == scan_id)
    res = await db.execute(stmt)
    scan = res.scalar_one_or_none()

    if not scan:
        raise ValueError(f"Scan '{scan_id}' not found in database.")

    if scan.status in ("completed", "completed_with_warnings", "failed", "cancelled"):
        logger.info("Scan %s already in terminal state %s, skipping.", scan_id, scan.status)
        return scan

    # Parse requested layers
    try:
        layers = json.loads(scan.layers_requested_json) if scan.layers_requested_json else ["static"]
    except Exception:
        layers = ["static"]

    ctx = StageContext(
        scan_id=scan.id,
        project_id=scan.project_id,
        user_id=scan.user_id,
        layers=layers,
        commit_hash=scan.commit_hash,
        rule_set_version=scan.rule_set_version,
    )

    # Transition scan to running
    if not scan.started_at:
        scan.started_at = datetime.datetime.now(datetime.timezone.utc)
    scan.status = "running"
    await db.commit()

    stages = [
        PrepareStage(),
        StaticAnalysisStage(),
        LogicReviewStage(),
        DynamicTestingStage(),
        MergeStage(),
        ReportStage(),
    ]

    try:
        for stage in stages:
            # Check for cancellation before executing each stage
            await db.refresh(scan)
            if scan.status == "cancelled":
                ctx.is_cancelled = True
                logger.info("Scan %s was cancelled by user.", scan_id)
                break

            logger.info("Executing stage %s for scan %s", stage.name, scan_id)
            await stage.execute(ctx, db)

    except StageError as se:
        logger.error("Stage error in scan %s: %s", scan_id, se)
        await db.rollback()
        scan.status = "failed"
        scan.error_message = str(se)
        scan.completed_at = datetime.datetime.now(datetime.timezone.utc)
        await db.commit()
    except Exception as e:
        logger.exception("Unexpected exception in scan %s: %s", scan_id, e)
        await db.rollback()
        scan.status = "failed"
        scan.error_message = f"Internal pipeline failure: {e}"
        scan.completed_at = datetime.datetime.now(datetime.timezone.utc)
        await db.commit()

    await db.refresh(scan)
    return scan
