"""Report stage: finalizes scan status, calculates summaries, logs audit trail (M4-07, TRD Section 6)."""

import datetime
import json
import secrets
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kairo_api.models.report import AuditEvent
from kairo_api.models.scan import Scan, Stage
from kairo_worker.stages.base import BaseStage, StageContext


class ReportStage(BaseStage):
    name = "report"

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

        # Check statuses of other stages
        all_stages_stmt = select(Stage).where(Stage.scan_id == ctx.scan_id)
        all_stages_res = await db.execute(all_stages_stmt)
        all_stages = all_stages_res.scalars().all()

        has_failed_stage = any(s.status == "failed" for s in all_stages if s.name != self.name)
        has_warnings = bool(ctx.warnings) or any(
            s.status == "skipped" and s.name in ("static", "dynamic", "logic") for s in all_stages
        )

        scan_stmt = select(Scan).where(Scan.id == ctx.scan_id)
        scan_res = await db.execute(scan_stmt)
        scan = scan_res.scalar_one_or_none()

        if scan:
            if has_failed_stage or has_warnings:
                scan.status = "completed_with_warnings"
            else:
                scan.status = "completed"
            scan.completed_at = datetime.datetime.now(datetime.timezone.utc)

            # Generate ReportDocument and persist Report record
            try:
                import hashlib
                from kairo_api.models.project import Project
                from kairo_api.models.report import Report
                from kairo_reports.builder import build_report_document
                from kairo_reports.json_export import export_json

                proj_stmt = select(Project).where(Project.id == ctx.project_id)
                proj_res = await db.execute(proj_stmt)
                project = proj_res.scalar_one_or_none()
                project_name = project.name if project else "Project"

                doc = build_report_document(
                    scan_id=ctx.scan_id,
                    project_id=ctx.project_id,
                    project_name=project_name,
                    commit_hash=scan.commit_hash or "HEAD",
                    created_at=scan.created_at,
                    completed_at=scan.completed_at,
                    layers_executed=ctx.layers,
                    rule_set_version=scan.rule_set_version or "2026.04",
                    findings=ctx.merged_findings,
                    routes=ctx.routes,
                )
                json_str = export_json(doc)
                content_hash = hashlib.sha256(json_str.encode("utf-8")).hexdigest()

                report_rec = Report(
                    id=f"rep_{secrets.token_hex(12)}",
                    scan_id=scan.id,
                    project_id=scan.project_id,
                    format="json",
                    storage_key=f"reports/{scan.project_id}/{scan.id}/report.v1.json",
                    content_hash=content_hash,
                )
                db.add(report_rec)
            except Exception as e:
                ctx.warnings.append(f"Failed to generate report artifact: {e}")

            # Audit event for scan completion
            audit = AuditEvent(
                id=f"aud_{secrets.token_hex(12)}",
                user_id=ctx.user_id,
                action="scan.completed",
                resource_type="scan",
                resource_id=scan.id,
                metadata_json=json.dumps(
                    {
                        "findings_count": len(ctx.merged_findings),
                        "routes_count": len(ctx.routes),
                        "warnings": ctx.warnings,
                        "status": scan.status,
                    }
                ),
            )
            db.add(audit)

        if stage_record:
            stage_record.status = "completed"
            stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)

        await db.commit()
