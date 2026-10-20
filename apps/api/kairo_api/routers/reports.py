"""Report generation, download, and unlisted share links router (US-10, FR-R1 through FR-R9, FR-F6)."""

import datetime
import hashlib
import json
import secrets
from typing import Annotated, Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kairo_api.database import get_db
from kairo_api.dependencies.auth import get_current_user
from kairo_api.dependencies.ownership import require_scan_owner
from kairo_api.models.finding import EvidenceRecord, FindingRecord
from kairo_api.models.project import Project
from kairo_api.models.report import AuditEvent, Report, ShareLink
from kairo_api.models.scan import RouteInventory, Scan, Stage
from kairo_api.models.user import User
from kairo_findings.models import CodeLocation, Evidence, Finding, FindingBase, FindingStatus
from kairo_reports.builder import build_report_document
from kairo_reports.html import export_html
from kairo_reports.json_export import export_json
from kairo_reports.models import ReportDocument
from kairo_reports.pdf import export_pdf
from kairo_reports.sarif import export_sarif

router = APIRouter(tags=["Reports"])


class GenerateReportRequest(BaseModel):
    format: str = Field(default="json", pattern="^(json|sarif|pdf)$")


class CreateShareLinkRequest(BaseModel):
    expiry_days: int = Field(default=14, ge=1, le=30)  # AS-09


async def _compile_scan_report_doc(scan: Scan, db: AsyncSession) -> ReportDocument:
    """Helper to assemble a full ReportDocument from database state."""
    # Load project
    proj_stmt = select(Project).where(Project.id == scan.project_id)
    proj_res = await db.execute(proj_stmt)
    project = proj_res.scalar_one_or_none()
    project_name = project.name if project else "Project"

    # Load findings
    f_stmt = select(FindingRecord).where(FindingRecord.scan_id == scan.id)
    f_res = await db.execute(f_stmt)
    db_findings = f_res.scalars().all()

    # Load evidences for each finding
    findings_for_builder: List[Any] = []
    for f in db_findings:
        ev_stmt = select(EvidenceRecord).where(EvidenceRecord.finding_id == f.id)
        ev_res = await db.execute(ev_stmt)
        db_evidences = ev_res.scalars().all()

        ev_list: List[Evidence] = []
        for dev in db_evidences:
            headers = None
            if dev.request_headers_json:
                try:
                    headers = json.loads(dev.request_headers_json)
                except Exception:
                    headers = None

            ev_list.append(
                Evidence(
                    layer=dev.layer,
                    description=dev.description,
                    request_method=dev.request_method,
                    request_url=dev.request_url,
                    request_headers=headers,
                    request_body=dev.request_body_masked,
                    response_status=dev.response_status,
                    response_body=dev.response_body_masked,
                )
            )

        loc = None
        if f.file_path and f.start_line:
            loc = CodeLocation(
                file_path=f.file_path,
                start_line=f.start_line,
                end_line=f.end_line or f.start_line,
                snippet=f.snippet,
            )

        f_model = Finding(
            id=f.id,
            project_id=f.project_id,
            scan_id=f.scan_id,
            status=FindingStatus(f.status) if f.status in ("open", "fixed", "dismissed") else FindingStatus.OPEN,
            dismissal_reason=f.dismissal_reason,
            first_seen_scan_id=f.scan_id,
            last_seen_scan_id=f.scan_id,
            vulnerability_class=f.vulnerability_class,
            title=f.title,
            severity=f.severity,
            confidence=f.confidence,
            plain_language_explanation=f.plain_language_explanation,
            remediation_advice=f.remediation_advice,
            framework=f.framework,
            fingerprint=f.fingerprint,
            location=loc,
            route_path=f.route_path,
            route_method=f.route_method,
            is_ai_assisted=f.is_ai_assisted,
            evidence=ev_list,
        )
        findings_for_builder.append(f_model)

    # Load stages to see which executed
    st_stmt = select(Stage).where(Stage.scan_id == scan.id)
    st_res = await db.execute(st_stmt)
    stages = st_res.scalars().all()
    executed = [s.name for s in stages if s.status == "completed"]
    skipped = [s.name for s in stages if s.status in ("skipped", "failed")]

    # Load route inventory records for this scan
    r_stmt = select(RouteInventory).where(RouteInventory.scan_id == scan.id)
    r_res = await db.execute(r_stmt)
    db_routes = r_res.scalars().all()

    return build_report_document(
        scan_id=scan.id,
        project_id=scan.project_id,
        project_name=project_name,
        commit_hash=scan.commit_hash or "HEAD",
        created_at=scan.created_at,
        completed_at=scan.completed_at,
        layers_executed=executed or ["static"],
        layers_skipped=skipped,
        rule_set_version=scan.rule_set_version or "2026.04",
        findings=findings_for_builder,
        routes=db_routes,
    )


@router.get("/scans/{scan_id}/report", response_model=ReportDocument)
async def get_scan_report(
    scan: Annotated[Scan, Depends(require_scan_owner)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Retrieve full report.v1 document for a scan (FR-R1, FR-R3)."""
    return await _compile_scan_report_doc(scan, db)


@router.get("/scans/{scan_id}/export/sarif")
async def export_scan_sarif(
    scan: Annotated[Scan, Depends(require_scan_owner)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Export scan findings as schema-valid SARIF 2.1.0 document (FR-R4)."""
    doc = await _compile_scan_report_doc(scan, db)
    sarif_data = export_sarif(doc)
    filename = f"kairo-scan-{scan.id[:8]}.sarif.json"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(
        content=json.dumps(sarif_data, indent=2),
        media_type="application/sarif+json",
        headers=headers,
    )


@router.get("/scans/{scan_id}/export/json")
async def export_scan_json(
    scan: Annotated[Scan, Depends(require_scan_owner)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Export scan report following report.v1 JSON schema (FR-R3)."""
    doc = await _compile_scan_report_doc(scan, db)
    json_content = export_json(doc)
    filename = f"kairo-report-{scan.id[:8]}.json"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(
        content=json_content,
        media_type="application/json",
        headers=headers,
    )


@router.get("/scans/{scan_id}/export/html")
async def export_scan_html(
    scan: Annotated[Scan, Depends(require_scan_owner)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Export scan report as accessible, print-styled HTML for PDF printing (FR-R2)."""
    doc = await _compile_scan_report_doc(scan, db)
    html_content = export_html(doc)
    return Response(
        content=html_content,
        media_type="text/html",
    )


@router.get("/scans/{scan_id}/export/pdf")
async def export_scan_pdf(
    scan: Annotated[Scan, Depends(require_scan_owner)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Export scan report as a high-quality, downloadable PDF document."""
    doc = await _compile_scan_report_doc(scan, db)
    pdf_bytes = export_pdf(doc, redact_evidence=False)
    filename = f"kairo-audit-report-{scan.id[:8]}.pdf"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers=headers,
    )




@router.post("/scans/{scan_id}/reports", status_code=status.HTTP_201_CREATED)
async def generate_report(
    req: GenerateReportRequest,
    scan: Annotated[Scan, Depends(require_scan_owner)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Generate and store a report artifact (US-10)."""
    report_id = f"rep_{secrets.token_hex(12)}"
    storage_key = f"reports/{scan.project_id}/{scan.id}/{report_id}.{req.format}"
    content_hash = hashlib.sha256(storage_key.encode("utf-8")).hexdigest()

    report = Report(
        id=report_id,
        scan_id=scan.id,
        project_id=scan.project_id,
        format=req.format,
        storage_key=storage_key,
        content_hash=content_hash,
    )
    db.add(report)

    audit = AuditEvent(
        id=f"aud_{secrets.token_hex(12)}",
        user_id=current_user.id,
        action="report.generated",
        resource_type="report",
        resource_id=report_id,
    )
    db.add(audit)
    await db.commit()

    return {
        "id": report.id,
        "scan_id": report.scan_id,
        "format": report.format,
        "created_at": report.created_at.isoformat(),
    }


@router.get("/reports/{report_id}")
async def get_report_metadata(
    report_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get report metadata."""
    stmt = (
        select(Report)
        .join(Project, Report.project_id == Project.id)
        .where(Report.id == report_id, Project.user_id == current_user.id)
    )
    res = await db.execute(stmt)
    report = res.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    return {
        "id": report.id,
        "scan_id": report.scan_id,
        "format": report.format,
        "storage_key": report.storage_key,
        "content_hash": report.content_hash,
        "created_at": report.created_at.isoformat(),
    }


@router.post("/reports/{report_id}/share")
async def create_share_link(
    report_id: str,
    req: CreateShareLinkRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Create an unlisted, expiring share link (FR-R8). Stores token hash only."""
    stmt = (
        select(Report)
        .join(Project, Report.project_id == Project.id)
        .where(Report.id == report_id, Project.user_id == current_user.id)
    )
    res = await db.execute(stmt)
    report = res.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    expires_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=req.expiry_days)

    share = ShareLink(
        id=f"shr_{secrets.token_hex(12)}",
        report_id=report.id,
        token_hash=token_hash,
        expires_at=expires_at,
    )
    db.add(share)

    audit = AuditEvent(
        id=f"aud_{secrets.token_hex(12)}",
        user_id=current_user.id,
        action="report.share_created",
        resource_type="report",
        resource_id=report.id,
    )
    db.add(audit)
    await db.commit()

    return {
        "share_id": share.id,
        "share_token": token,
        "share_url": f"/s/{token}",
        "expires_at": expires_at.isoformat(),
    }


@router.delete("/shares/{share_id}")
async def revoke_share_link(
    share_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Revoke an active share link immediately."""
    stmt = (
        select(ShareLink)
        .join(Report, ShareLink.report_id == Report.id)
        .join(Project, Report.project_id == Project.id)
        .where(ShareLink.id == share_id, Project.user_id == current_user.id)
    )
    res = await db.execute(stmt)
    share = res.scalar_one_or_none()
    if not share:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Share link not found.")

    share.is_revoked = True
    await db.commit()
    return {"status": "revoked", "share_id": share.id}


async def _resolve_shared_report_doc(token: str, db: AsyncSession) -> ReportDocument:
    """Helper to validate token and compile report document."""
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

    stmt = select(ShareLink).where(
        ShareLink.token_hash == token_hash,
        ShareLink.is_revoked.is_(False),
    )
    res = await db.execute(stmt)
    share = res.scalar_one_or_none()
    if not share:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shared report link not found, expired, or revoked.",
        )

    expires_at = share.expires_at.replace(tzinfo=datetime.timezone.utc) if share.expires_at.tzinfo is None else share.expires_at
    if expires_at <= datetime.datetime.now(datetime.timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shared report link has expired.",
        )

    r_stmt = select(Report).where(Report.id == share.report_id)
    r_res = await db.execute(r_stmt)
    report = r_res.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Referenced report not found.")

    s_stmt = select(Scan).where(Scan.id == report.scan_id)
    s_res = await db.execute(s_stmt)
    scan = s_res.scalar_one_or_none()
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")

    return await _compile_scan_report_doc(scan, db)


@router.get("/s/{token}")
async def view_shared_report(token: str, db: Annotated[AsyncSession, Depends(get_db)]):
    """Public unlisted access to shared report via valid token. Redacts evidence by default (FR-R8)."""
    doc = await _resolve_shared_report_doc(token, db)
    shared_json = export_json(doc, redact_evidence=True)
    return Response(content=shared_json, media_type="application/json")


@router.get("/s/{token}/export/pdf")
async def export_shared_pdf(token: str, db: Annotated[AsyncSession, Depends(get_db)]):
    """Download shared report directly as a high-quality PDF document (FR-R8)."""
    doc = await _resolve_shared_report_doc(token, db)
    pdf_bytes = export_pdf(doc, redact_evidence=True)
    filename = f"kairo-report-{token[:8]}.pdf"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)


@router.get("/s/{token}/export/sarif")
async def export_shared_sarif(token: str, db: Annotated[AsyncSession, Depends(get_db)]):
    """Download shared report as SARIF 2.1.0 document."""
    doc = await _resolve_shared_report_doc(token, db)
    sarif_data = export_sarif(doc)
    filename = f"kairo-report-{token[:8]}.sarif.json"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(
        content=json.dumps(sarif_data, indent=2),
        media_type="application/sarif+json",
        headers=headers,
    )


@router.get("/s/{token}/export/json")
async def export_shared_json(token: str, db: Annotated[AsyncSession, Depends(get_db)]):
    """Download shared report as JSON document."""
    doc = await _resolve_shared_report_doc(token, db)
    json_content = export_json(doc, redact_evidence=True)
    filename = f"kairo-report-{token[:8]}.json"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(content=json_content, media_type="application/json", headers=headers)


@router.get("/s/{token}/export/html")
async def export_shared_html(token: str, db: Annotated[AsyncSession, Depends(get_db)]):
    """View shared report as clean printable HTML."""
    doc = await _resolve_shared_report_doc(token, db)
    html_content = export_html(doc, redact_evidence=True)
    return Response(content=html_content, media_type="text/html")

