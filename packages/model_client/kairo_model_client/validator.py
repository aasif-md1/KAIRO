"""JSON schema and citation line validation for model logic review outputs (FR-L2, FR-L3, FR-L6, M2-09, M2-10)."""

import json
from typing import Dict, List, Optional, Set
from pydantic import ValidationError

from kairo_findings.fingerprint import compute_finding_fingerprint
from kairo_findings.models import (
    CodeLocation,
    Confidence,
    Evidence,
    FindingBase,
    Severity,
    VulnerabilityClass,
)
from kairo_findings.rubric import compute_severity
from kairo_model_client.errors import ModelMalformedError
from kairo_model_client.models import ModelVerdictOutput, VerdictType

VERDICT_TO_CLASS = {
    VerdictType.MISSING_AUTHENTICATION: VulnerabilityClass.V01,
    VerdictType.MISSING_OWNERSHIP_CHECK: VulnerabilityClass.V02,
    VerdictType.MISSING_ROLE_CHECK: VulnerabilityClass.V03,
    VerdictType.CLIENT_SIDE_ONLY: VulnerabilityClass.V04,
    VerdictType.MASS_ASSIGNMENT: VulnerabilityClass.V12,
}


def parse_and_validate_verdict(raw_json_str: str) -> ModelVerdictOutput:
    """Parse JSON string and validate against ModelVerdictOutput schema (FR-L2)."""
    cleaned = raw_json_str.strip()
    # Clean possible markdown fence wrappers or surrounding text
    if "{" in cleaned and "}" in cleaned:
        start_idx = cleaned.find("{")
        end_idx = cleaned.rfind("}")
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            cleaned = cleaned[start_idx : end_idx + 1]

    try:
        data = json.loads(cleaned)
        return ModelVerdictOutput.model_validate(data)
    except (json.JSONDecodeError, ValidationError) as e:
        raise ModelMalformedError(f"Model output failed schema validation: {e}") from e


def validate_citations(
    output: ModelVerdictOutput,
    valid_lines_by_file: Dict[str, Set[int]],
) -> bool:
    """Validate that every citation names a file and line range present in the submitted context (FR-L3)."""
    if not output.citations:
        # If output claims a vulnerability but has zero citations, it is invalid per FR-L3
        return False

    for cit in output.citations:
        # Match normalized file path
        norm_file = cit.file.replace("\\", "/")
        matching_file = None
        for known_file in valid_lines_by_file:
            if known_file == norm_file or known_file.endswith(norm_file) or norm_file.endswith(known_file):
                matching_file = known_file
                break

        if not matching_file:
            return False

        known_lines = valid_lines_by_file[matching_file]
        # Check that cited line range falls within submitted lines
        if cit.start_line > cit.end_line:
            return False

        citation_range = set(range(cit.start_line, cit.end_line + 1))
        if not citation_range.issubset(known_lines):
            return False

    return True


def convert_verdict_to_finding(
    output: ModelVerdictOutput,
    valid_lines_by_file: Dict[str, Set[int]],
    framework: Optional[str] = None,
) -> Optional[FindingBase]:
    """Convert validated model verdict into a normalized FindingBase (FR-L6)."""
    if output.verdict in (VerdictType.SAFE, VerdictType.UNCERTAIN):
        return None

    vuln_class = VERDICT_TO_CLASS.get(output.verdict)
    if not vuln_class:
        return None

    # Validate citations
    if not validate_citations(output, valid_lines_by_file):
        return None

    first_cit = output.citations[0]
    location = CodeLocation(
        file_path=first_cit.file,
        start_line=first_cit.start_line,
        end_line=first_cit.end_line,
        snippet=f"Resource: {output.affected_resource} | Control: {output.missing_control}",
    )

    # Route method and path parse
    parts = output.route_id.split(" ", 1)
    route_method = parts[0] if len(parts) == 2 else "UNKNOWN"
    route_path = parts[1] if len(parts) == 2 else output.route_id

    # Compute deterministic fingerprint
    fp = compute_finding_fingerprint(
        vulnerability_class=vuln_class.value,
        target_path=route_path or first_cit.file,
        method=route_method,
        symbol_name=output.affected_resource,
    )

    # FR-L6: Logic review confidence is rated LIKELY at most
    confidence = Confidence.LIKELY

    # Severity comes from rubric, never from model
    is_admin = "admin" in route_path.lower()
    has_write = route_method.upper() in {"POST", "PUT", "PATCH", "DELETE"}
    severity = compute_severity(
        vuln_class=vuln_class,
        confidence=confidence,
        has_write_impact=has_write,
        is_admin_route=is_admin,
    )

    evidence = [
        Evidence(
            layer="logic",
            description=(
                f"AI logic review identified {output.verdict.value} on {output.route_id}. "
                f"Missing control: {output.missing_control}"
            ),
            code_location=location,
        )
    ]

    return FindingBase(
        vulnerability_class=vuln_class,
        title=f"AI Logic Review: {output.missing_control[:60]}",
        severity=severity,
        confidence=confidence,
        plain_language_explanation=output.explanation,
        remediation_advice=f"Implement proper authorization checks for {output.affected_resource}: {output.missing_control}",
        framework=framework,
        fingerprint=fp,
        location=location,
        route_path=route_path,
        route_method=route_method,
        is_ai_assisted=True,
        evidence=evidence,
    )
