"""Merge stage: combines layer outputs, applies rubric, checks prior statuses (M4-01, FR-F1, FR-F2)."""

import datetime
import json
import secrets
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kairo_api.models.finding import EvidenceRecord, FindingRecord
from kairo_api.models.scan import Stage
from kairo_findings import merge_layer_findings
from kairo_worker.stages.base import BaseStage, StageContext, StageError


class MergeStage(BaseStage):
    name = "merge"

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

        try:
            # 1. Merge all raw layer findings using the deterministic rubric
            merged = merge_layer_findings(ctx.raw_findings)
            ctx.merged_findings = merged

            # 2. Query existing project findings to carry forward dismissed / fixed status (FR-F3)
            past_stmt = select(FindingRecord).where(
                FindingRecord.project_id == ctx.project_id,
                FindingRecord.scan_id != ctx.scan_id,
            )
            past_res = await db.execute(past_stmt)
            past_findings = {f.fingerprint: f for f in past_res.scalars().all()}

            # 3. Persist merged findings to DB
            for f in merged:
                finding_id = f"fnd_{secrets.token_hex(12)}"
                status = "open"
                dismissal_reason = None

                if f.fingerprint in past_findings:
                    prior = past_findings[f.fingerprint]
                    if prior.status == "dismissed":
                        status = "dismissed"
                        dismissal_reason = prior.dismissal_reason

                finding_rec = FindingRecord(
                    id=finding_id,
                    project_id=ctx.project_id,
                    scan_id=ctx.scan_id,
                    fingerprint=f.fingerprint,
                    vulnerability_class=f.vulnerability_class.value,
                    title=f.title,
                    severity=f.severity.value,
                    confidence=f.confidence.value,
                    status=status,
                    dismissal_reason=dismissal_reason,
                    plain_language_explanation=f.plain_language_explanation,
                    remediation_advice=f.remediation_advice,
                    framework=f.framework,
                    file_path=f.location.file_path if f.location else None,
                    start_line=f.location.start_line if f.location else None,
                    end_line=f.location.end_line if f.location else None,
                    snippet=f.location.snippet if f.location else None,
                    route_path=f.route_path,
                    route_method=f.route_method,
                    is_ai_assisted=f.is_ai_assisted,
                )
                db.add(finding_rec)

                # Persist evidence records if any
                for ev in f.evidence:
                    headers_json = None
                    if getattr(ev, "request_headers", None):
                        headers_json = json.dumps(ev.request_headers)

                    ev_rec = EvidenceRecord(
                        id=f"ev_{secrets.token_hex(12)}",
                        finding_id=finding_id,
                        layer=ev.layer,
                        description=ev.description,
                        request_method=getattr(ev, "request_method", None),
                        request_url=getattr(ev, "request_url", None),
                        request_headers_json=headers_json,
                        request_body_masked=getattr(ev, "request_body", None),
                        response_status=getattr(ev, "response_status", None),
                        response_body_masked=getattr(ev, "response_body", None),
                    )
                    db.add(ev_rec)

            if stage_record:
                stage_record.status = "completed"
                stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
            await db.commit()

        except Exception as e:
            if stage_record:
                stage_record.status = "failed"
                stage_record.error_message = f"Merge stage failed: {e}"
                stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
                await db.commit()
            raise StageError(f"Merge stage failed: {e}") from e
