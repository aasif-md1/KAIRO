"""Test end-to-end scan on aasif-md1/ai-resume-builder repository."""

import asyncio
import os
import shutil
from pathlib import Path

from kairo_api.database import AsyncSessionLocal, engine, Base
from kairo_api.models.project import Project, ProjectConfig
from kairo_api.models.report import Report
from kairo_api.models.scan import Scan, Stage
from kairo_api.models.user import User
from kairo_worker.pipeline import run_scan_pipeline


async def main():
    print("Initializing database...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # 1. Get or create a test user
        user = User(
            id="usr_test_eval_01",
            email="developer@test.kairo",
            login="aasif-md1",
            github_id=987654,
            name="Aasif",
        )
        await db.merge(user)
        await db.commit()

        # 2. Create the project for ai-resume-builder
        proj_id = "prj_ai_resume_builder"
        project = Project(
            id=proj_id,
            user_id="usr_test_eval_01",
            name="ai-resume-builder",
            repo_full_name="aasif-md1/ai-resume-builder",
            default_branch="main",
            source_type="github",
            encrypted_data_key="test_data_key_hex_64",
        )
        await db.merge(project)

        config = ProjectConfig(
            id="cfg_ai_resume_builder",
            project_id=proj_id,
            test_port=3000,
            ai_review_enabled=False,
        )
        await db.merge(config)
        await db.commit()

        # 3. Create Scan record
        scan_id = "scn_ai_resume_001"
        scan = Scan(
            id=scan_id,
            project_id=proj_id,
            user_id="usr_test_eval_01",
            status="queued",
            layers_requested_json='["static", "dynamic", "logic"]',
        )
        await db.merge(scan)

        # Initialize stages
        for stage_name in ["prepare", "static", "logic", "dynamic", "merge", "report"]:
            st = Stage(
                id=f"stg_{scan_id}_{stage_name}",
                scan_id=scan_id,
                name=stage_name,
                status="pending",
            )
            await db.merge(st)

        await db.commit()
        print(f"Project '{project.name}' and Scan '{scan_id}' registered.")

    # 4. Run the full worker pipeline
    print("\nStarting KAIRO multi-stage pipeline on aasif-md1/ai-resume-builder...")
    async with AsyncSessionLocal() as db:
        await run_scan_pipeline(scan_id, db)
    print("Pipeline run completed!")

    # 5. Inspect scan results and generated report from database
    async with AsyncSessionLocal() as db:
        from kairo_api.models.finding import FindingRecord
        from sqlalchemy import select

        res_scan = await db.execute(select(Scan).where(Scan.id == scan_id))
        final_scan = res_scan.scalar_one()

        res_findings = await db.execute(select(FindingRecord).where(FindingRecord.scan_id == scan_id))
        findings = res_findings.scalars().all()

        res_report = await db.execute(select(Report).where(Report.scan_id == scan_id))
        reports = res_report.scalars().all()
        report = reports[-1] if reports else None

        from kairo_api.models.scan import RouteInventory

        res_routes = await db.execute(select(RouteInventory).where(RouteInventory.scan_id == scan_id))
        routes = res_routes.scalars().all()

        res_stages = await db.execute(select(Stage).where(Stage.scan_id == scan_id))
        stages = res_stages.scalars().all()

        print("\n" + "=" * 60)
        print("KAIRO AUDIT REPORT SUMMARY: ai-resume-builder")
        print("=" * 60)
        print(f"Status: {final_scan.status}")
        print("\nPipeline Stages:")
        for stg in stages:
            print(f"  Stage [{stg.name}]: {stg.status} (Error: {stg.error_message or 'None'})")

        print(f"\nRoutes Discovered: {len(routes)}")
        print(f"Total Findings Detected: {len(findings)}")

        if routes:
            print("\nRoute Inventory Sample:")
            for r in routes[:10]:
                print(f"  • [{r.method}] {r.path} -> {r.handler_file}:{r.start_line} (Auth: {r.auth_signal})")

        print("\nFindings Detail:")
        if not findings:
            print("  No security vulnerabilities identified in repository.")
        for f in findings:
            print(f"  [{f.severity}] {f.title}")
            print(f"     Rule: {f.rule_id} | Confidence: {f.confidence}")
            print(f"     Location: {f.file_path}:{f.start_line}")
            print(f"     Remediation: {f.remediation[:80]}...")

        if report:
            from kairo_api.routers.reports import _compile_scan_report_doc
            from kairo_reports.sarif import export_sarif
            from kairo_reports.json_export import export_json

            import json
            doc = await _compile_scan_report_doc(final_scan, db)
            sarif_data = export_sarif(doc)
            json_str = export_json(doc)

            print(f"\nGenerated Audit Report Document:")
            print(f"  Report ID: {report.id}")
            print(f"  Format: {report.format}")
            print(f"  Storage Key: {report.storage_key}")
            print(f"  SHA-256 Hash: {report.content_hash}")
            print(f"  Report Project: {doc.summary.project_name}")
            print(f"  Scan ID: {doc.summary.scan_id}")
            print(f"  SARIF Version: {sarif_data.get('version')}")
            print(f"  Report JSON Size: {len(json_str)} bytes")
            print(f"  Total Findings in Report: {doc.overview.total_findings}")
            print(f"  Severity Breakdown: {doc.overview.severity_counts}")
            print(f"  Confidence Breakdown: {doc.overview.confidence_counts}")
        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
