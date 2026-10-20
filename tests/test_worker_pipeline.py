"""Unit and integration tests for apps/worker and background stage pipeline (M1-28, M4-01)."""

import datetime
import json
import secrets
from pathlib import Path
import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from kairo_api.database import Base, engine
from kairo_api.models.finding import FindingRecord
from kairo_api.models.project import Attestation, Project, ProjectConfig
from kairo_api.models.scan import RouteInventory, Scan, Stage
from kairo_api.models.user import User
from kairo_worker.pipeline import run_scan_pipeline
from kairo_worker.worker import run_scan_job, worker_loop


@pytest_asyncio.fixture(autouse=True)
async def init_test_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield


@pytest.mark.asyncio
async def test_worker_end_to_end_pipeline(tmp_path: Path):
    """Verify that worker pipeline runs prepare, static, merge, and report stages on sample code."""
    # 1. Setup sample project source with express routes and flaws
    project_id = f"prj_{secrets.token_hex(8)}"
    uploads_dir = Path("uploads") / project_id / "extracted"
    uploads_dir.mkdir(parents=True, exist_ok=True)

    sample_app = uploads_dir / "app.js"
    sample_app.write_text(
        """
        const express = require('express');
        const cors = require('cors');
        const app = express();
        app.use(cors({ origin: '*', credentials: true }));

        // Hardcoded secret
        const JWT_SECRET = 'supersecretjwtkeythatisshouldneverbecommitted';

        // Unauthenticated write route (V01)
        app.post('/api/users/delete', (req, res) => {
            res.json({ status: 'deleted' });
        });

        // Protected get route
        app.get('/api/profile', requireAuth, (req, res) => {
            res.json({ user: req.user });
        });

        app.listen(3000);
        """,
        encoding="utf-8",
    )

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as db:
        # Create user & project
        user = User(
            id=f"usr_{secrets.token_hex(8)}",
            github_id=12345,
            login="testdev",
            name="Test Developer",
            email="dev@example.com",
            terms_accepted_at=datetime.datetime.now(datetime.timezone.utc),
        )
        db.add(user)

        project = Project(
            id=project_id,
            user_id=user.id,
            name="worker-sample-app",
            repo_full_name="testdev/worker-sample-app",
            default_branch="main",
            source_type="archive",
        )
        db.add(project)

        attestation = Attestation(
            id=f"att_{secrets.token_hex(8)}",
            project_id=project.id,
            user_id=user.id,
            terms_text="Authorized to test",
            content_hash="abc123hash",
        )
        db.add(attestation)

        # Create scan record with stages
        scan_id = f"scn_{secrets.token_hex(8)}"
        scan = Scan(
            id=scan_id,
            project_id=project.id,
            user_id=user.id,
            status="queued",
            layers_requested_json=json.dumps(["static", "dynamic"]),
        )
        db.add(scan)

        stages = ["prepare", "static", "dynamic", "merge", "report"]
        for s_name in stages:
            db.add(
                Stage(
                    id=f"stg_{secrets.token_hex(8)}",
                    scan_id=scan_id,
                    name=s_name,
                    status="pending",
                )
            )

        await db.commit()

        # 2. Run scan pipeline
        completed_scan = await run_scan_pipeline(scan_id, db)
        assert completed_scan.status in ("completed", "completed_with_warnings")
        assert completed_scan.started_at is not None
        assert completed_scan.completed_at is not None

        # 3. Verify Stages in DB
        stg_res = await db.execute(select(Stage).where(Stage.scan_id == scan_id))
        all_stages = {s.name: s for s in stg_res.scalars().all()}

        assert all_stages["prepare"].status == "completed"
        assert all_stages["static"].status == "completed"
        assert all_stages["dynamic"].status == "skipped"  # Runner not connected yet
        assert all_stages["merge"].status == "completed"
        assert all_stages["report"].status == "completed"

        # 4. Verify RouteInventory persisted
        rt_res = await db.execute(select(RouteInventory).where(RouteInventory.scan_id == scan_id))
        routes = rt_res.scalars().all()
        assert len(routes) >= 2
        route_paths = [r.path for r in routes]
        assert "/api/users/delete" in route_paths
        assert "/api/profile" in route_paths

        # Check route auth signals
        delete_route = next(r for r in routes if r.path == "/api/users/delete")
        assert delete_route.method == "POST"
        assert delete_route.auth_signal == "absent"

        # 5. Verify Findings persisted
        fnd_res = await db.execute(select(FindingRecord).where(FindingRecord.scan_id == scan_id))
        findings = fnd_res.scalars().all()
        assert len(findings) > 0

        finding_classes = {f.vulnerability_class for f in findings}
        # Should detect V01 (open write route) and V10 (permissive CORS)
        assert "V01" in finding_classes
        assert "V10" in finding_classes

        # Verify finding attributes
        v01_finding = next(f for f in findings if f.vulnerability_class == "V01")
        assert v01_finding.status == "open"
        assert v01_finding.severity in ("Critical", "High")
        assert v01_finding.fingerprint is not None
        assert len(v01_finding.plain_language_explanation) > 0


@pytest.mark.asyncio
async def test_worker_polling_loop_claims_queued_scan():
    """Verify worker_loop claims a queued scan and executes it to completion."""
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    project_id = f"prj_{secrets.token_hex(8)}"

    async with session_factory() as db:
        user = User(
            id=f"usr_{secrets.token_hex(8)}",
            github_id=98765,
            login="polluser",
            name="Poll User",
            email="poll@example.com",
            terms_accepted_at=datetime.datetime.now(datetime.timezone.utc),
        )
        db.add(user)

        project = Project(
            id=project_id,
            user_id=user.id,
            name="queued-test-project",
            source_type="archive",
        )
        db.add(project)

        scan_id = f"scn_{secrets.token_hex(8)}"
        scan = Scan(
            id=scan_id,
            project_id=project.id,
            user_id=user.id,
            status="queued",
            layers_requested_json=json.dumps(["static"]),
        )
        db.add(scan)

        for s_name in ["prepare", "static", "merge", "report"]:
            db.add(
                Stage(
                    id=f"stg_{secrets.token_hex(8)}",
                    scan_id=scan_id,
                    name=s_name,
                    status="pending",
                )
            )

        await db.commit()

    # Run worker loop in single-execution mode
    await worker_loop(poll_interval=0.1, run_once=True)

    async with session_factory() as db:
        res = await db.execute(select(Scan).where(Scan.id == scan_id))
        updated_scan = res.scalar_one_or_none()
        assert updated_scan is not None
        assert updated_scan.status in ("completed", "completed_with_warnings")
        assert updated_scan.completed_at is not None


@pytest.mark.asyncio
async def test_worker_pipeline_handles_cancellation():
    """Verify that cancelling a scan halts execution cleanly."""
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    project_id = f"prj_{secrets.token_hex(8)}"

    async with session_factory() as db:
        user = User(
            id=f"usr_{secrets.token_hex(8)}",
            github_id=11111,
            login="canceluser",
            name="Cancel User",
            email="cancel@example.com",
            terms_accepted_at=datetime.datetime.now(datetime.timezone.utc),
        )
        db.add(user)

        project = Project(
            id=project_id,
            user_id=user.id,
            name="cancel-test-project",
            source_type="archive",
        )
        db.add(project)

        scan_id = f"scn_{secrets.token_hex(8)}"
        scan = Scan(
            id=scan_id,
            project_id=project.id,
            user_id=user.id,
            status="cancelled",  # Marked cancelled before or during run
            error_message="User requested cancellation.",
            layers_requested_json=json.dumps(["static"]),
        )
        db.add(scan)

        await db.commit()

        # Run pipeline
        res_scan = await run_scan_pipeline(scan_id, db)
        assert res_scan.status == "cancelled"
