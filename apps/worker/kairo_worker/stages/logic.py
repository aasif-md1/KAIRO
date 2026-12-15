"""Logic review worker stage: route context assembly, ModelClient verification (M2-15)."""

import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kairo_api.models.scan import Stage
from kairo_worker.config import worker_settings
from kairo_worker.stages.base import BaseStage, StageContext


class LogicReviewStage(BaseStage):
    name = "logic"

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

        if "logic" not in ctx.layers or not worker_settings.AI_REVIEW_ENABLED:
            if stage_record:
                stage_record.status = "skipped"
                stage_record.error_message = "Logic review not requested or disabled by feature flag."
                stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
                await db.commit()
            return

        # Execute logic review with LogicReviewer
        try:
            from kairo_model_client import (
                DataClass,
                DeepSeekAdapter,
                DeterministicFakeAdapter,
                LogicReviewer,
                ProviderGate,
            )

            provider = worker_settings.MODEL_PROVIDER.lower()
            if provider == "deepseek" and worker_settings.MODEL_API_KEY:
                client = DeepSeekAdapter(
                    api_key=worker_settings.MODEL_API_KEY,
                    base_url=worker_settings.MODEL_BASE_URL or None,
                )
            else:
                client = DeterministicFakeAdapter()
            reviewer = LogicReviewer(client=client, gate=ProviderGate())

            if ctx.source_dir and ctx.routes:
                logic_findings = await reviewer.review_routes(
                    routes=ctx.routes,
                    project_root=ctx.source_dir,
                    data_class=DataClass.BENCHMARK_OR_DEV,
                )
                ctx.raw_findings.extend(logic_findings)

            if stage_record:
                stage_record.status = "completed"
                stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
            await db.commit()
        except Exception as e:
            if stage_record:
                stage_record.status = "failed"
                stage_record.error_message = f"Logic review stage failed: {e}"
                stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
            await db.commit()
