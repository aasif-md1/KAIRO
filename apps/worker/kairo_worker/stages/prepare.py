"""Prepare stage: resolves project files, extracts archive if needed, validates snapshot (TRD M0, M1)."""

import datetime
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kairo_api.models.scan import Stage
from kairo_worker.config import worker_settings
from kairo_worker.stages.base import BaseStage, StageContext, StageError


class PrepareStage(BaseStage):
    name = "prepare"

    async def execute(self, ctx: StageContext, db: AsyncSession) -> None:
        # Load or create Stage record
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

        # Resolve project source directory
        base_upload = Path(worker_settings.UPLOAD_DIR) / ctx.project_id
        extracted_dir = base_upload / "extracted"

        if extracted_dir.exists() and any(extracted_dir.iterdir()):
            ctx.source_dir = extracted_dir
        elif base_upload.exists() and any(base_upload.iterdir()):
            # Check for zip archive to auto-extract
            zip_files = list(base_upload.glob("*.zip"))
            if zip_files:
                from kairo_api.services.archive_service import validate_and_extract_zip
                try:
                    validate_and_extract_zip(zip_files[0], extracted_dir)
                    ctx.source_dir = extracted_dir
                except Exception as e:
                    if stage_record:
                        stage_record.status = "failed"
                        stage_record.error_message = f"Failed to extract project archive: {e}"
                        stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
                        await db.commit()
                    raise StageError(f"Failed to extract project archive: {e}") from e
            else:
                ctx.source_dir = base_upload
        else:
            # Check if project is a GitHub repository to clone or DB-stored ZIP archive
            from kairo_api.models.project import Project, ProjectArchive
            from kairo_api.models.user import User
            from kairo_api.services.archive_service import validate_and_extract_zip
            import subprocess

            stmt_proj = select(Project).where(Project.id == ctx.project_id)
            res_proj = await db.execute(stmt_proj)
            project = res_proj.scalar_one_or_none()

            cloned = False
            if project and project.repo_full_name:
                stmt_user = select(User).where(User.id == ctx.user_id)
                res_user = await db.execute(stmt_user)
                owner_user = res_user.scalar_one_or_none()
                gh_token = getattr(owner_user, "github_access_token", None) if owner_user else None

                extracted_dir.mkdir(parents=True, exist_ok=True)
                if gh_token:
                    clone_url = f"https://x-access-token:{gh_token}@github.com/{project.repo_full_name}.git"
                else:
                    clone_url = f"https://github.com/{project.repo_full_name}.git"
                try:
                    subprocess.run(
                        ["git", "clone", "--depth", "1", clone_url, str(extracted_dir)],
                        check=True,
                        capture_output=True,
                        timeout=60,
                    )
                    ctx.source_dir = extracted_dir
                    cloned = True
                except Exception as e:
                    safe_err = str(e).replace(gh_token, "<REDACTED>") if gh_token else str(e)
                    ctx.warnings.append(f"Failed to clone GitHub repo {project.repo_full_name}: {safe_err}")
            elif project:
                arch_row = (
                    await db.execute(select(ProjectArchive).where(ProjectArchive.project_id == project.id))
                ).scalar_one_or_none()
                if arch_row and arch_row.archive_bytes:
                    base_upload.mkdir(parents=True, exist_ok=True)
                    zip_path = base_upload / "source.zip"
                    zip_path.write_bytes(arch_row.archive_bytes)
                    validate_and_extract_zip(zip_path, extracted_dir)
                    ctx.source_dir = extracted_dir
                    cloned = True

            if not cloned:
                # Fallback: create empty placeholder directory so engine runs safely
                extracted_dir.mkdir(parents=True, exist_ok=True)
                ctx.source_dir = extracted_dir
                ctx.warnings.append("Project repository source files not found; analyzed empty directory.")

        if stage_record:
            stage_record.status = "completed"
            stage_record.completed_at = datetime.datetime.now(datetime.timezone.utc)
            await db.commit()
