"""Static analysis stage: AST engine, framework extractors, route inventory, rule checks (M1-28, TRD Section 7)."""

import datetime
import json
import secrets
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kairo_analysis import StaticAnalysisEngine
from kairo_api.models.scan import RouteInventory, Stage
from kairo_worker.stages.base import BaseStage, StageContext, StageError


class StaticAnalysisStage(BaseStage):
    name = "static"

    async def execute(self, ctx: StageContext, db: AsyncSession) -> None:
        stmt = select(Stage).where(Stage.scan_id == ctx.scan_id, Stage.name == self.name)
        res = await db.execute(stmt)
        stage_record = res.scalar_one_or_none()

        now = datetime.datetime.now(datetime.timezone.utc)
        if stage_record:
            stage_record.status = "running"
            stage_record.started_at = now
            await db.commit()

        if ctx.is_cancelled:
            if stage_record:
                stage_record.status = "cancelled"
                stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
                await db.commit()
            return

        if "static" not in ctx.layers:
            if stage_record:
                stage_record.status = "skipped"
                stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
                await db.commit()
            return

        if not ctx.source_dir or not ctx.source_dir.exists():
            if stage_record:
                stage_record.status = "failed"
                stage_record.error_message = "Source directory missing for static analysis."
                stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
                await db.commit()
            raise StageError("Source directory missing for static analysis.")

        try:
            engine = StaticAnalysisEngine()
            result = engine.analyze(ctx.source_dir)

            ctx.routes = result.routes
            ctx.scanned_files_count = result.scanned_files_count
            ctx.raw_findings.extend(result.findings)

            # Persist route inventory records to database (FR-S2)
            for r in result.routes:
                route_rec = RouteInventory(
                    id=f"rt_{secrets.token_hex(12)}",
                    scan_id=ctx.scan_id,
                    method=r.method,
                    path=r.path,
                    handler_name=(r.handler_name.splitlines()[0][:120] if r.handler_name else None),
                    file_path=r.handler_file,
                    line_number=r.start_line,
                    auth_signal=r.authentication.value,
                    ownership_signal=r.ownership_check.value,
                    role_signal=r.role_check.value,
                    middleware_stack_json=json.dumps(r.middleware) if r.middleware else None,
                )
                db.add(route_rec)

            if stage_record:
                stage_record.status = "completed"
                stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
            await db.commit()

        except Exception as e:
            if stage_record:
                stage_record.status = "failed"
                stage_record.error_message = f"Static analysis failed: {e}"
                stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
                await db.commit()
            raise StageError(f"Static analysis failed: {e}") from e
