"""Report data document schemas conforming to report.v1 (FR-R1, FR-R3, TRD Section 11)."""

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from kairo_findings.models import (
    Confidence,
    FindingStatus,
    Severity,
    VulnerabilityClass,
)


class VulnerabilityReference(BaseModel):
    cwe_id: str
    owasp_category: str
    description: str


VULNERABILITY_REFERENCES: Dict[VulnerabilityClass, VulnerabilityReference] = {
    VulnerabilityClass.V01: VulnerabilityReference(
        cwe_id="CWE-306",
        owasp_category="A01:2021-Broken Access Control",
        description="Missing Authentication for Critical Function",
    ),
    VulnerabilityClass.V02: VulnerabilityReference(
        cwe_id="CWE-639",
        owasp_category="A01:2021-Broken Access Control",
        description="Authorization Bypass Through User-Controlled Key (IDOR/BOLA)",
    ),
    VulnerabilityClass.V03: VulnerabilityReference(
        cwe_id="CWE-269",
        owasp_category="A01:2021-Broken Access Control",
        description="Improper Privilege Management / Role Tampering",
    ),
    VulnerabilityClass.V04: VulnerabilityReference(
        cwe_id="CWE-602",
        owasp_category="A01:2021-Broken Access Control",
        description="Client-Side Enforcement of Server-Side Security",
    ),
    VulnerabilityClass.V05: VulnerabilityReference(
        cwe_id="CWE-798",
        owasp_category="A07:2021-Identification and Authentication Failures",
        description="Use of Hard-coded Credentials or Secrets",
    ),
    VulnerabilityClass.V06: VulnerabilityReference(
        cwe_id="CWE-287",
        owasp_category="A07:2021-Identification and Authentication Failures",
        description="Improper Authentication and Token Misuse",
    ),
    VulnerabilityClass.V07: VulnerabilityReference(
        cwe_id="CWE-916",
        owasp_category="A02:2021-Cryptographic Failures",
        description="Use of Password Hash With Insufficient Computational Effort",
    ),
    VulnerabilityClass.V08: VulnerabilityReference(
        cwe_id="CWE-89",
        owasp_category="A03:2021-Injection",
        description="Improper Neutralization of Special Elements used in an SQL Command",
    ),
    VulnerabilityClass.V09: VulnerabilityReference(
        cwe_id="CWE-799",
        owasp_category="A04:2021-Insecure Design",
        description="Improper Control of Generation of Frequent Architectural Requests",
    ),
    VulnerabilityClass.V10: VulnerabilityReference(
        cwe_id="CWE-942",
        owasp_category="A05:2021-Security Misconfiguration",
        description="Permissive Cross-Origin Resource Sharing Policy",
    ),
    VulnerabilityClass.V11: VulnerabilityReference(
        cwe_id="CWE-284",
        owasp_category="A01:2021-Broken Access Control",
        description="Improper Access Control / Missing Tenant Row Isolation",
    ),
    VulnerabilityClass.V12: VulnerabilityReference(
        cwe_id="CWE-915",
        owasp_category="A08:2021-Software and Data Integrity Failures",
        description="Improperly Controlled Modification of Dynamically-Determined Object Attributes",
    ),
    VulnerabilityClass.V13: VulnerabilityReference(
        cwe_id="CWE-489",
        owasp_category="A05:2021-Security Misconfiguration",
        description="Active Debug Code in Production Environment",
    ),
}


class ReportCodeLocation(BaseModel):
    file_path: str
    start_line: int
    end_line: int
    snippet: Optional[str] = None


class ReportEvidence(BaseModel):
    layer: str
    description: str
    request_method: Optional[str] = None
    request_url: Optional[str] = None
    request_headers: Optional[Dict[str, str]] = None
    request_body: Optional[str] = None
    response_status: Optional[int] = None
    response_body: Optional[str] = None
    code_location: Optional[ReportCodeLocation] = None


class ReportFinding(BaseModel):
    id: str
    fingerprint: str
    title: str
    vulnerability_class: VulnerabilityClass
    severity: Severity
    confidence: Confidence
    status: FindingStatus = FindingStatus.OPEN
    dismissal_reason: Optional[str] = None
    plain_language_explanation: str
    remediation_advice: str
    framework: Optional[str] = None
    location: Optional[ReportCodeLocation] = None
    route_path: Optional[str] = None
    route_method: Optional[str] = None
    is_ai_assisted: bool = False
    evidence: List[ReportEvidence] = Field(default_factory=list)
    references: Optional[VulnerabilityReference] = None


class DismissedFinding(BaseModel):
    finding_id: str
    fingerprint: str
    title: str
    vulnerability_class: VulnerabilityClass
    severity: Severity
    dismissal_reason: str
    dismissed_at: Optional[str] = None


class ResultOverview(BaseModel):
    total_findings: int
    severity_counts: Dict[str, int]
    confidence_counts: Dict[str, int]
    dismissed_count: int = 0


class ScanSummary(BaseModel):
    scan_id: str
    project_id: str
    project_name: str
    commit_hash: str
    scan_date: str
    duration_seconds: float
    layers_executed: List[str]
    layers_skipped: List[str]
    model_provider: Optional[str] = None
    model_name: Optional[str] = None
    prompt_version: Optional[str] = None
    rule_set_version: str = "2026.04"
    kairo_version: str = "0.1.0"


class ScopeAndLimits(BaseModel):
    routes_analyzed: int
    files_scanned: int
    statement: str = (
        "KAIRO audits access control and secrets for the configured routes and files. "
        "A clean report indicates no matching patterns were detected within this scope, "
        "but does not guarantee total application security or the complete absence of other vulnerability types."
    )


class RouteInventoryItem(BaseModel):
    id: str
    method: str
    path: str
    framework: str
    auth_signal: str
    ownership_signal: str
    handler_file: Optional[str] = None
    start_line: Optional[int] = None


class ReportGlossary(BaseModel):
    terms: Dict[str, str] = Field(
        default_factory=lambda: {
            "IDOR / BOLA": "Insecure Direct Object Reference / Broken Object Level Authorization occurs when an application exposes a reference to an internal object without verifying the requester's ownership.",
            "Authentication": "Verifying the declared identity of a user or process via credentials or session tokens.",
            "Authorization": "Determining whether an identified user possesses the explicit permissions to access a specific resource or perform an action.",
            "Privilege Escalation": "An unauthorized elevation of rights, allowing standard accounts to execute administrative actions.",
            "Rate Limiting": "Restricting the frequency of client requests to protect sensitive endpoints from brute force and denial of service.",
            "Static Analysis": "Inspection of source code ASTs and data flows without executing the application.",
            "Logic Review": "AI-assisted inspection of complex authorization semantics and role validation within application logic.",
            "Dynamic Testing": "Active probing of running endpoints within an ephemeral sandbox to confirm reproducibility.",
        }
    )


class ReportDocument(BaseModel):
    schema_version: str = "report.v1"
    summary: ScanSummary
    overview: ResultOverview
    findings: List[ReportFinding] = Field(default_factory=list)
    dismissed_findings: List[DismissedFinding] = Field(default_factory=list)
    scope_and_limits: ScopeAndLimits
    routes: List[RouteInventoryItem] = Field(default_factory=list)
    glossary: ReportGlossary = Field(default_factory=ReportGlossary)
