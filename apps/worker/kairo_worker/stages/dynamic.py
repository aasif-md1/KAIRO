"""Dynamic testing worker stage: runner coordination, sandbox test driver (M3-24)."""

import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kairo_api.models.scan import Stage
from kairo_worker.stages.base import BaseStage, StageContext


class DynamicTestingStage(BaseStage):
    name = "dynamic"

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

        if "dynamic" not in ctx.layers:
            if stage_record:
                stage_record.status = "skipped"
                stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
                await db.commit()
            return

        # Dynamic test execution (M3-24)
        try:
            import json
            from kairo_api.models.project import ProjectConfig
            from kairo_runner import RunnerAgent
            from kairo_tester import AccountConfig, DynamicTestConfig

            # Query project configuration for start command, env vars, and accounts
            cfg_stmt = select(ProjectConfig).where(ProjectConfig.project_id == ctx.project_id)
            cfg_res = await db.execute(cfg_stmt)
            project_config = cfg_res.scalar_one_or_none()

            start_cmd = project_config.start_command if project_config else None
            port = project_config.test_port if project_config and project_config.test_port else 3000

            env_vars: dict[str, str] = {}
            raw_env = getattr(project_config, "env_vars_encrypted", None)
            if raw_env:
                try:
                    parsed_env = json.loads(raw_env)
                    if isinstance(parsed_env, dict):
                        env_vars = {str(k): str(v) for k, v in parsed_env.items()}
                except Exception:
                    ctx.warnings.append("Dynamic testing: failed to parse configured env_vars.")

            accounts: list[AccountConfig] = []
            test_acc_data = getattr(project_config, "test_accounts_json", None) or getattr(project_config, "test_accounts_encrypted", None)
            if test_acc_data:
                try:
                    acc_list = json.loads(test_acc_data)
                    if isinstance(acc_list, list):
                        for a in acc_list:
                            accounts.append(AccountConfig(**a))
                except Exception:
                    ctx.warnings.append("Dynamic testing: failed to parse configured test_accounts.")

            if not start_cmd and not accounts:
                if stage_record:
                    stage_record.status = "skipped"
                    stage_record.error_message = "No start command or test accounts configured. Configure in project settings to run live sandbox attacks."
                    stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
                    ctx.warnings.append("Dynamic testing skipped: no start command or accounts configured.")
                    await db.commit()
                return

            if not ctx.source_dir or not ctx.routes:
                if stage_record:
                    stage_record.status = "skipped"
                    stage_record.error_message = "No routes discovered during static analysis to drive dynamic tests."
                    stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
                    ctx.warnings.append("Dynamic testing skipped: no routes discovered.")
                    await db.commit()
                return

            test_cfg = DynamicTestConfig(
                base_url=f"http://127.0.0.1:{port}",
                accounts=accounts,
            )

            agent = RunnerAgent()
            job_result = await agent.execute_job(
                workspace_dir=ctx.source_dir,
                routes=ctx.routes,
                test_config=test_cfg,
                start_command=start_cmd,
                env=env_vars,
                port=port,
            )
            ctx.raw_findings.extend(job_result.findings)

            if job_result.errors:
                err_text = "; ".join(job_result.errors)
                ctx.warnings.append(f"Dynamic testing completed with errors: {err_text}")
                if stage_record:
                    stage_record.status = "failed"
                    stage_record.error_message = err_text
                    stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
                await db.commit()
                return

            if stage_record:
                stage_record.status = "completed"
                stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
            await db.commit()

        except Exception as e:
            if stage_record:
                stage_record.status = "failed"
                stage_record.error_message = f"Dynamic testing stage failed: {e}"
                stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
            await db.commit()
