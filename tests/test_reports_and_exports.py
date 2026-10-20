"""Milestone 4 Test Suite: Report data document, SARIF 2.1.0, JSON/HTML exports, share links, and comparison."""

import datetime
import json
import secrets
import pytest
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from kairo_analysis.models import FrameworkType, RouteInventoryRecord
from kairo_api.database import get_db
from kairo_api.dependencies.auth import get_current_user
from kairo_api.main import app
from kairo_api.models.finding import FindingRecord
from kairo_api.models.project import Project
from kairo_api.models.scan import Scan, Stage
from kairo_api.models.user import User
from kairo_findings.models import (
    CodeLocation,
    Confidence,
    Evidence,
    FindingBase,
    FindingStatus,
    Severity,
    VulnerabilityClass,
)
from kairo_reports.builder import build_report_document
from kairo_reports.html import export_html
from kairo_reports.json_export import export_json
from kairo_reports.models import ReportDocument
from kairo_reports.sarif import export_sarif


def create_sample_findings() -> list[FindingBase]:
    f1 = FindingBase(
        vulnerability_class=VulnerabilityClass.V02,
        title="Cross-Account Object Access (IDOR on /api/notes/:id)",
        severity=Severity.HIGH,
        confidence=Confidence.CONFIRMED,
        plain_language_explanation="User B accessed User A's private notes without proper tenant isolation.",
        remediation_advice="Verify that note.user_id matches the session user.",
        fingerprint="fp_idor_test_001",
        route_path="/api/notes/:id",
        route_method="GET",
        location=CodeLocation(file_path="src/routes/notes.py", start_line=45, end_line=50, snippet="def get_note(id):"),
        evidence=[
            Evidence(
                layer="dynamic",
                description="Cross-account read confirmed via dynamic sandbox test.",
                request_method="GET",
                request_url="http://testapp/api/notes/note_123",
                request_headers={"Authorization": "[REDACTED]"},
                request_body="secret_payload",
                response_status=200,
                response_body='{"id": "note_123", "secret": "leaked"}',
            )
        ],
    )
    f2 = FindingBase(
        vulnerability_class=VulnerabilityClass.V01,
        title="Open Route Permitted Without Authentication",
        severity=Severity.CRITICAL,
        confidence=Confidence.CONFIRMED,
        plain_language_explanation="Public access permitted to sensitive deletion endpoint.",
        remediation_advice="Add authentication dependency.",
        fingerprint="fp_open_route_002",
        route_path="/api/admin/purge",
        route_method="DELETE",
        location=CodeLocation(file_path="src/admin.py", start_line=12, end_line=15),
    )
    return [f1, f2]


def test_report_document_compilation_and_sorting():
    """Verify report.v1 compiles correctly and sorts by Severity (Critical first) then Confidence."""
    findings = create_sample_findings()
    route = RouteInventoryRecord(
        id="fastapi:GET:/api/notes/:id",
        method="GET",
        path="/api/notes/:id",
        framework=FrameworkType.FASTAPI,
        handler_name="get_note",
        handler_file="src/routes/notes.py",
        start_line=45,
        end_line=50,
    )

    doc = build_report_document(
        scan_id="scan_101",
        project_id="proj_101",
        project_name="Test Project",
        commit_hash="a1b2c3d4",
        findings=findings,
        routes=[route],
        files_scanned=25,
    )

    assert doc.schema_version == "report.v1"
    assert doc.summary.project_name == "Test Project"
    assert doc.overview.total_findings == 2
    assert doc.overview.severity_counts["Critical"] == 1
    assert doc.overview.severity_counts["High"] == 1
    assert doc.overview.confidence_counts["Confirmed"] == 2

    # Verification of sorting: Critical (V01) MUST precede High (V02)
    assert doc.findings[0].severity == Severity.CRITICAL
    assert doc.findings[0].vulnerability_class == VulnerabilityClass.V01
    assert doc.findings[1].severity == Severity.HIGH
    assert doc.findings[1].vulnerability_class == VulnerabilityClass.V02

    # Check Scope & limits
    assert doc.scope_and_limits.routes_analyzed == 1
    assert "KAIRO audits access control" in doc.scope_and_limits.statement


def test_sarif_export_conformance():
    """Verify SARIF 2.1.0 output complies with spec rules (FR-R4)."""
    findings = create_sample_findings()
    doc = build_report_document(
        scan_id="scan_101",
        project_id="proj_101",
        project_name="Test Project",
        commit_hash="a1b2c3d4",
        findings=findings,
    )

    sarif = export_sarif(doc)

    assert sarif["version"] == "2.1.0"
    assert sarif["$schema"].endswith("sarif-schema-2.1.0.json")
    runs = sarif["runs"]
    assert len(runs) == 1

    driver = runs[0]["tool"]["driver"]
    assert driver["name"] == "KAIRO"
    assert len(driver["rules"]) == 2

    results = runs[0]["results"]
    assert len(results) == 2

    # Check level mapping: Critical and High must map to 'error'
    for res in results:
        assert res["level"] == "error"
        assert "kairoFingerprint/v1" in res["partialFingerprints"]
        assert len(res["locations"]) > 0
        phys = res["locations"][0]["physicalLocation"]
        assert phys["artifactLocation"]["uri"] in ("src/routes/notes.py", "src/admin.py")


def test_json_export_and_evidence_redaction():
    """Verify JSON export and FR-R8 shared view evidence suppression."""
    findings = create_sample_findings()
    doc = build_report_document(
        scan_id="scan_101",
        project_id="proj_101",
        project_name="Test Project",
        commit_hash="a1b2c3d4",
        findings=findings,
    )

    # 1. Full export retains request/response
    full_json = export_json(doc, redact_evidence=False)
    data = json.loads(full_json)
    f_idor = next(f for f in data["findings"] if f["vulnerability_class"] == "V02")
    assert len(f_idor["evidence"]) == 1
    assert f_idor["evidence"][0]["request_body"] == "secret_payload"

    # 2. Shared export redacts request/response payloads
    shared_json = export_json(doc, redact_evidence=True)
    shared_data = json.loads(shared_json)
    f_shared = next(f for f in shared_data["findings"] if f["vulnerability_class"] == "V02")
    assert len(f_shared["evidence"]) == 1
    assert "request_body" not in f_shared["evidence"][0]
    assert "response_body" not in f_shared["evidence"][0]
    assert "Evidence details omitted in shared view" in f_shared["evidence"][0]["description"]


def test_html_print_export_structure():
    """Verify HTML export contains tagged sections and plain-language definitions (FR-R2, FR-R6)."""
    findings = create_sample_findings()
    doc = build_report_document(
        scan_id="scan_101",
        project_id="proj_101",
        project_name="Test Project",
        commit_hash="a1b2c3d4",
        findings=findings,
    )

    html_out = export_html(doc)
    assert "<!DOCTYPE html>" in html_out
    assert "KAIRO Security Audit Report" in html_out
    assert "1. Result Overview" in html_out
    assert "2. Findings (2)" in html_out
    assert "4. Scope and Limitations" in html_out
    assert "5. Appendix" in html_out
    assert "IDOR / BOLA" in html_out


@pytest.mark.asyncio
async def test_api_report_and_share_endpoints():
    """Test full API integration for reports, exports, share link lifecycle, and scan comparison."""
    uid = f"usr_{secrets.token_hex(4)}"
    mock_user = User(
        id=uid,
        github_id=secrets.randbelow(1_000_000_000),
        login=f"owner_{secrets.token_hex(4)}",
        email=f"{uid}@kairo.test",
        terms_accepted_at=datetime.datetime.now(datetime.timezone.utc),
    )
    mock_project = Project(
        id=f"proj_{secrets.token_hex(4)}",
        user_id=uid,
        name="Audit App",
        repo_full_name="test/app",
    )
    pid = mock_project.id
    s1_id = f"scan_{secrets.token_hex(4)}"
    s2_id = f"scan_{secrets.token_hex(4)}"

    mock_scan_1 = Scan(
        id=s1_id,
        project_id=pid,
        user_id=uid,
        status="completed",
        commit_hash="c1111111",
        rule_set_version="2026.04",
        created_at=datetime.datetime.now(datetime.timezone.utc),
        completed_at=datetime.datetime.now(datetime.timezone.utc),
    )
    mock_scan_2 = Scan(
        id=s2_id,
        project_id=pid,
        user_id=uid,
        status="completed",
        commit_hash="c2222222",
        rule_set_version="2026.04",
        created_at=datetime.datetime.now(datetime.timezone.utc),
        completed_at=datetime.datetime.now(datetime.timezone.utc),
    )
    mock_stage = Stage(id=f"stg_{secrets.token_hex(4)}", scan_id=s1_id, name="static", status="completed")

    f_rec_1 = FindingRecord(
        id=f"fnd_{secrets.token_hex(4)}",
        project_id=pid,
        scan_id=s1_id,
        fingerprint="fp_shared_vuln",
        vulnerability_class="V01",
        title="Missing Auth",
        severity="Critical",
        confidence="Confirmed",
        status="open",
        plain_language_explanation="Auth is missing.",
        remediation_advice="Add auth.",
    )
    f_rec_2 = FindingRecord(
        id=f"fnd_{secrets.token_hex(4)}",
        project_id=pid,
        scan_id=s2_id,
        fingerprint="fp_shared_vuln",
        vulnerability_class="V01",
        title="Missing Auth",
        severity="Critical",
        confidence="Confirmed",
        status="open",
        plain_language_explanation="Auth is missing.",
        remediation_advice="Add auth.",
    )
    f_rec_3 = FindingRecord(
        id=f"fnd_{secrets.token_hex(4)}",
        project_id=pid,
        scan_id=s2_id,
        fingerprint="fp_new_vuln",
        vulnerability_class="V02",
        title="New IDOR",
        severity="High",
        confidence="Confirmed",
        status="open",
        plain_language_explanation="New IDOR introduced.",
        remediation_advice="Check tenant.",
    )

    app.dependency_overrides[get_current_user] = lambda: mock_user

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        # Prepopulate entities
        async for session in app.dependency_overrides.get(get_db, get_db)():
            session.add_all([mock_user, mock_project, mock_scan_1, mock_scan_2, mock_stage, f_rec_1, f_rec_2, f_rec_3])
            await session.commit()
            break

        # 1. Fetch Report Document
        rep_resp = await client.get(f"/scans/{s1_id}/report")
        assert rep_resp.status_code == 200
        rep_data = rep_resp.json()
        assert rep_data["schema_version"] == "report.v1"
        assert rep_data["overview"]["total_findings"] == 1

        # 2. Export SARIF
        sarif_resp = await client.get(f"/scans/{s1_id}/export/sarif")
        assert sarif_resp.status_code == 200
        sarif_json = sarif_resp.json()
        assert sarif_json["version"] == "2.1.0"
        assert len(sarif_json["runs"][0]["results"]) == 1

        # 3. Export JSON
        json_resp = await client.get(f"/scans/{s1_id}/export/json")
        assert json_resp.status_code == 200
        assert "report.v1" in json_resp.text

        # 4. Export HTML
        html_resp = await client.get(f"/scans/{s1_id}/export/html")
        assert html_resp.status_code == 200
        assert "<!DOCTYPE html>" in html_resp.text

        # 5. Scan comparison (FR-F6)
        cmp_resp = await client.get(f"/scans/{s1_id}/compare/{s2_id}")
        assert cmp_resp.status_code == 200
        cmp_data = cmp_resp.json()
        assert cmp_data["unchanged_count"] == 1
        assert cmp_data["new_count"] == 1
        assert cmp_data["fixed_count"] == 0

        # 6. Generate Report Artifact
        gen_resp = await client.post(f"/scans/{s1_id}/reports", json={"format": "json"})
        assert gen_resp.status_code == 201
        report_id = gen_resp.json()["id"]

        # 7. Create Share Link (FR-R8)
        share_resp = await client.post(f"/reports/{report_id}/share", json={"expiry_days": 7})
        assert share_resp.status_code == 200
        share_token = share_resp.json()["share_token"]
        share_id = share_resp.json()["share_id"]

        # 8. View Shared Report (Public access without auth)
        app.dependency_overrides.pop(get_current_user, None)
        view_resp = await client.get(f"/s/{share_token}")
        assert view_resp.status_code == 200
        shared_view_data = view_resp.json()
        assert shared_view_data["schema_version"] == "report.v1"

        # 9. Revoke Share Link
        app.dependency_overrides[get_current_user] = lambda: mock_user
        del_resp = await client.delete(f"/shares/{share_id}")
        assert del_resp.status_code == 200
        assert del_resp.json()["status"] == "revoked"

        # 10. Verify revoked link cannot be accessed
        app.dependency_overrides.pop(get_current_user, None)
        denied_resp = await client.get(f"/s/{share_token}")
        assert denied_resp.status_code == 404

    app.dependency_overrides.clear()
