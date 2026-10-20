"""Builder for compiling report.v1 documents from scan artifacts (M4-07, TRD Section 11)."""

import datetime
from typing import Any, Dict, List, Optional

from kairo_analysis.models import RouteInventoryRecord
from kairo_findings.models import (
    Confidence,
    FindingBase,
    FindingStatus,
    Severity,
    VulnerabilityClass,
)
from kairo_reports.models import (
    DismissedFinding,
    ReportCodeLocation,
    ReportDocument,
    ReportEvidence,
    ReportFinding,
    ReportGlossary,
    ResultOverview,
    RouteInventoryItem,
    ScanSummary,
    ScopeAndLimits,
    VULNERABILITY_REFERENCES,
)

SEVERITY_ORDER = {
    Severity.CRITICAL: 0,
    Severity.HIGH: 1,
    Severity.MEDIUM: 2,
    Severity.LOW: 3,
    Severity.INFORMATIONAL: 4,
}

CONFIDENCE_ORDER = {
    Confidence.CONFIRMED: 0,
    Confidence.LIKELY: 1,
    Confidence.POSSIBLE: 2,
}


def build_report_document(
    scan_id: str,
    project_id: str,
    project_name: str,
    commit_hash: str,
    created_at: Optional[datetime.datetime] = None,
    completed_at: Optional[datetime.datetime] = None,
    layers_executed: Optional[List[str]] = None,
    layers_skipped: Optional[List[str]] = None,
    model_provider: Optional[str] = None,
    model_name: Optional[str] = None,
    prompt_version: Optional[str] = None,
    rule_set_version: str = "2026.04",
    findings: Optional[List[Any]] = None,
    routes: Optional[List[RouteInventoryRecord]] = None,
    files_scanned: int = 0,
) -> ReportDocument:
    """Compile an immutable ReportDocument following report.v1 schema."""
    start_time = created_at or datetime.datetime.now(datetime.timezone.utc)
    end_time = completed_at or datetime.datetime.now(datetime.timezone.utc)
    if start_time.tzinfo is None:
        start_time = start_time.replace(tzinfo=datetime.timezone.utc)
    if end_time.tzinfo is None:
        end_time = end_time.replace(tzinfo=datetime.timezone.utc)
    duration = max(0.0, (end_time - start_time).total_seconds())

    summary = ScanSummary(
        scan_id=scan_id,
        project_id=project_id,
        project_name=project_name,
        commit_hash=commit_hash or "HEAD",
        scan_date=start_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        duration_seconds=round(duration, 2),
        layers_executed=layers_executed or ["static"],
        layers_skipped=layers_skipped or [],
        model_provider=model_provider,
        model_name=model_name,
        prompt_version=prompt_version,
        rule_set_version=rule_set_version,
    )

    report_findings: List[ReportFinding] = []
    dismissed_findings: List[DismissedFinding] = []

    sev_counts = {s.value: 0 for s in Severity}
    conf_counts = {c.value: 0 for c in Confidence}

    raw_list = findings or []
    for f in raw_list:
        # Determine status
        status_val = getattr(f, "status", "open")
        if isinstance(status_val, FindingStatus):
            status = status_val
        elif status_val == "dismissed":
            status = FindingStatus.DISMISSED
        elif status_val == "fixed":
            status = FindingStatus.FIXED
        else:
            status = FindingStatus.OPEN

        # Severity & confidence mapping
        sev = f.severity if isinstance(f.severity, Severity) else Severity(f.severity)
        conf = f.confidence if isinstance(f.confidence, Confidence) else Confidence(f.confidence)
        vuln_cls = (
            f.vulnerability_class
            if isinstance(f.vulnerability_class, VulnerabilityClass)
            else VulnerabilityClass(f.vulnerability_class)
        )

        finding_id = getattr(f, "id", f"fnd_{getattr(f, 'fingerprint', 'unknown')[:12]}")
        dismissal_reason = getattr(f, "dismissal_reason", None)

        if status == FindingStatus.DISMISSED:
            dismissed_findings.append(
                DismissedFinding(
                    finding_id=finding_id,
                    fingerprint=f.fingerprint,
                    title=f.title,
                    vulnerability_class=vuln_cls,
                    severity=sev,
                    dismissal_reason=dismissal_reason or "Marked as accepted risk or false positive",
                )
            )
            continue

        # Tally active findings
        sev_counts[sev.value] = sev_counts.get(sev.value, 0) + 1
        conf_counts[conf.value] = conf_counts.get(conf.value, 0) + 1

        # Build location
        loc = None
        raw_loc = getattr(f, "location", None)
        if raw_loc:
            loc = ReportCodeLocation(
                file_path=raw_loc.file_path,
                start_line=raw_loc.start_line,
                end_line=raw_loc.end_line,
                snippet=getattr(raw_loc, "snippet", None),
            )
        elif getattr(f, "file_path", None) and getattr(f, "start_line", None):
            loc = ReportCodeLocation(
                file_path=f.file_path,
                start_line=f.start_line,
                end_line=getattr(f, "end_line", f.start_line),
                snippet=getattr(f, "snippet", None),
            )

        # Build evidence list
        evidence_list: List[ReportEvidence] = []
        raw_evidence = getattr(f, "evidence", [])
        for ev in raw_evidence:
            ev_loc = None
            if getattr(ev, "code_location", None):
                ev_loc = ReportCodeLocation(
                    file_path=ev.code_location.file_path,
                    start_line=ev.code_location.start_line,
                    end_line=ev.code_location.end_line,
                    snippet=getattr(ev.code_location, "snippet", None),
                )
            evidence_list.append(
                ReportEvidence(
                    layer=getattr(ev, "layer", "static"),
                    description=getattr(ev, "description", ""),
                    request_method=getattr(ev, "request_method", None),
                    request_url=getattr(ev, "request_url", None),
                    request_headers=getattr(ev, "request_headers", None),
                    request_body=getattr(ev, "request_body", None) or getattr(ev, "request_body_masked", None),
                    response_status=getattr(ev, "response_status", None),
                    response_body=getattr(ev, "response_body", None) or getattr(ev, "response_body_masked", None),
                    code_location=ev_loc,
                )
            )

        ref = VULNERABILITY_REFERENCES.get(vuln_cls)

        rep_finding = ReportFinding(
            id=finding_id,
            fingerprint=f.fingerprint,
            title=f.title,
            vulnerability_class=vuln_cls,
            severity=sev,
            confidence=conf,
            status=status,
            dismissal_reason=dismissal_reason,
            plain_language_explanation=f.plain_language_explanation,
            remediation_advice=f.remediation_advice,
            framework=getattr(f, "framework", None),
            location=loc,
            route_path=getattr(f, "route_path", None),
            route_method=getattr(f, "route_method", None),
            is_ai_assisted=getattr(f, "is_ai_assisted", False),
            evidence=evidence_list,
            references=ref,
        )
        report_findings.append(rep_finding)

    # Sort report findings: Severity (Critical first) -> Confidence (Confirmed first)
    report_findings.sort(
        key=lambda item: (
            SEVERITY_ORDER.get(item.severity, 99),
            CONFIDENCE_ORDER.get(item.confidence, 99),
            item.title,
        )
    )

    overview = ResultOverview(
        total_findings=len(report_findings),
        severity_counts=sev_counts,
        confidence_counts=conf_counts,
        dismissed_count=len(dismissed_findings),
    )

    # Route inventory mapping
    route_items: List[RouteInventoryItem] = []
    if routes:
        for r in routes:
            auth_sig = getattr(r, "auth_signal", None) or getattr(r, "authentication", None)
            auth_str = auth_sig.value if hasattr(auth_sig, "value") else str(auth_sig or "unknown")
            own_sig = getattr(r, "ownership_signal", None) or getattr(r, "ownership_check", None)
            own_str = own_sig.value if hasattr(own_sig, "value") else str(own_sig or "unknown")
            fw = getattr(r, "framework", None)
            fw_str = fw.value if hasattr(fw, "value") else str(fw or "unknown")
            h_file = getattr(r, "handler_file", None) or getattr(r, "file_path", None)
            s_line = getattr(r, "start_line", None) or getattr(r, "line_number", None)

            route_items.append(
                RouteInventoryItem(
                    id=getattr(r, "id", f"{r.method}:{r.path}"),
                    method=r.method,
                    path=r.path,
                    framework=fw_str,
                    auth_signal=auth_str,
                    ownership_signal=own_str,
                    handler_file=h_file,
                    start_line=s_line,
                )
            )

    scope = ScopeAndLimits(
        routes_analyzed=len(route_items),
        files_scanned=files_scanned or max(1, len(route_items)),
    )

    return ReportDocument(
        summary=summary,
        overview=overview,
        findings=report_findings,
        dismissed_findings=dismissed_findings,
        scope_and_limits=scope,
        routes=route_items,
        glossary=ReportGlossary(),
    )
