"""KAIRO Reporting Engine (FR-R1 through FR-R9, TRD Section 11)."""

from kairo_reports.builder import build_report_document
from kairo_reports.json_export import export_json
from kairo_reports.models import (
    DismissedFinding,
    FindingStatus,
    ReportDocument,
    ReportFinding,
    ReportGlossary,
    ResultOverview,
    RouteInventoryItem,
    ScanSummary,
    ScopeAndLimits,
)
from kairo_reports.pdf import export_pdf
from kairo_reports.sarif import export_sarif

__all__ = [
    "ReportDocument",
    "ScanSummary",
    "ResultOverview",
    "ReportFinding",
    "DismissedFinding",
    "FindingStatus",
    "ScopeAndLimits",
    "RouteInventoryItem",
    "ReportGlossary",
    "build_report_document",
    "export_sarif",
    "export_json",
    "export_pdf",
]
