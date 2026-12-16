"""Dynamic testing worker stage: runner coordination, sandbox test driver (M3-24)."""

import datetime
from pathlib import Path
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kairo_api.models.scan import Stage
from kairo_worker.stages.base import BaseStage, StageContext


def _autodetect_start_command(source_dir: Optional[Path]) -> tuple[Optional[str], int]:
    """Infer a sandbox start command and port from repository files when not configured."""
    if not source_dir or not source_dir.exists():
        return None, 3000

    import json as _json

    candidate_dirs: list[str] = ["", "server", "backend", "api"]
    try:
        top_dirs = [d for d in source_dir.iterdir() if d.is_dir() and d.name not in ("node_modules", ".git", ".venv", "__pycache__")]
        for d in top_dirs[:3]:
            candidate_dirs.append(d.name)
            for sub in ("server", "backend", "api"):
                if (d / sub).is_dir():
                    candidate_dirs.append(f"{d.name}/{sub}")
    except Exception:
        pass

    # Pass 1: prefer explicit backend/production entrypoints ("start", "main", index.js, Python)
    for sub in candidate_dirs:
        base = source_dir / sub if sub else source_dir
        pkg_file = base / "package.json"
        if pkg_file.exists():
            try:
                pkg = _json.loads(pkg_file.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                pkg = {}
            scripts = pkg.get("scripts") if isinstance(pkg.get("scripts"), dict) else {}
            prefix = f"cd {sub} && " if sub else ""
            if "start" in scripts:
                return f"{prefix}npm install --legacy-peer-deps --omit=dev --no-audit --no-fund && npm start", 3000
            main_entry = pkg.get("main")
            if isinstance(main_entry, str) and main_entry.strip():
                return f"{prefix}npm install --legacy-peer-deps --omit=dev --no-audit --no-fund && node {main_entry.strip()}", 3000
            for candidate in ("index.js", "server.js", "app.js"):
                if (base / candidate).exists():
                    return f"{prefix}npm install --legacy-peer-deps --omit=dev --no-audit --no-fund && node {candidate}", 3000
        else:
            for candidate in ("index.js", "server.js", "app.js"):
                if (base / candidate).exists():
                    rel_entry = f"{sub}/{candidate}" if sub else candidate
                    if (source_dir / "package.json").exists():
                        return f"npm install --legacy-peer-deps --omit=dev --no-audit --no-fund && node {rel_entry}", 3000
                    return f"node {rel_entry}", 3000

        req_file = base / "requirements.txt"
        if req_file.exists():
            prefix = f"cd {sub} && " if sub else ""
            req_text = req_file.read_text(encoding="utf-8", errors="replace").lower()
            if "fastapi" in req_text or "uvicorn" in req_text:
                for mod in ("main", "app", "server"):
                    if (base / f"{mod}.py").exists():
                        return f"{prefix}pip install -q -r requirements.txt && uvicorn {mod}:app --host 0.0.0.0 --port $PORT", 8000
            for mod in ("app.py", "main.py", "server.py"):
                if (base / mod).exists():
                    return f"{prefix}pip install -q -r requirements.txt && python {mod}", 5000

    # Pass 2: fallback to frontend/dev scripts (Vite, dev) when no backend start entrypoint exists
    for sub in candidate_dirs:
        base = source_dir / sub if sub else source_dir
        pkg_file = base / "package.json"
        if pkg_file.exists():
            try:
                pkg = _json.loads(pkg_file.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                pkg = {}
            scripts = pkg.get("scripts") if isinstance(pkg.get("scripts"), dict) else {}
            prefix = f"cd {sub} && " if sub else ""
            dev_script = str(scripts.get("dev") or "").lower()
            if "vite" in dev_script:
                return f"{prefix}npm install --legacy-peer-deps --no-audit --no-fund && npx vite --host 0.0.0.0 --port $PORT", 3000
            if "dev" in scripts:
                return f"{prefix}npm install --legacy-peer-deps --no-audit --no-fund && npm run dev", 3000

    return None, 3000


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

            if not start_cmd and ctx.source_dir:
                auto_cmd, auto_port = _autodetect_start_command(ctx.source_dir)
                if auto_cmd:
                    start_cmd = auto_cmd
                    if not (project_config and project_config.test_port):
                        port = auto_port
                    ctx.warnings.append(f"Dynamic testing: auto-detected start command '{start_cmd}' on port {port}.")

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

            if not ctx.source_dir:
                if stage_record:
                    stage_record.status = "skipped"
                    stage_record.error_message = "Source directory missing for dynamic tests."
                    stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
                    ctx.warnings.append("Dynamic testing skipped: source directory missing.")
                    await db.commit()
                return

            target_routes = list(ctx.routes or [])
            if not target_routes:
                from kairo_analysis.models import RouteInventoryRecord

                target_routes = [
                    RouteInventoryRecord(
                        id="rt_root_fallback",
                        method="GET",
                        path="/",
                        framework="unknown",
                        handler_file="index.html",
                        handler_name="root",
                        start_line=1,
                        end_line=1,
                        auth_signal="absent",
                        ownership_signal="absent",
                        role_signal="absent",
                    )
                ]
                ctx.warnings.append("Dynamic testing: no backend routes discovered; probing root '/' endpoint.")

            test_cfg = DynamicTestConfig(
                base_url=f"http://127.0.0.1:{port}",
                accounts=accounts,
            )

            agent = RunnerAgent()
            job_result = await agent.execute_job(
                workspace_dir=ctx.source_dir,
                routes=target_routes,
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
