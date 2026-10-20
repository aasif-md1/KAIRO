"""JSON exporter for KAIRO reports with optional evidence suppression (FR-R3, FR-R8)."""

import json
from typing import Any, Dict
from kairo_reports.models import ReportDocument


def export_json(report: ReportDocument, redact_evidence: bool = False, indent: int = 2) -> str:
    """Serialize ReportDocument to JSON string.
    
    If redact_evidence is True (FR-R8 shared view mode), dynamic request/response bodies 
    and headers are omitted from the serialized findings.
    """
    data: Dict[str, Any] = report.model_dump(mode="json")

    if redact_evidence:
        for finding in data.get("findings", []):
            for ev in finding.get("evidence", []):
                ev.pop("request_headers", None)
                ev.pop("request_body", None)
                ev.pop("response_body", None)
                ev["description"] = f"{ev.get('description', '')} (Evidence details omitted in shared view)"

    return json.dumps(data, indent=indent, sort_keys=True)
