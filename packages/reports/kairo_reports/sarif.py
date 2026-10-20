"""SARIF 2.1.0 exporter for KAIRO reports (FR-R4, TRD Section 11)."""

from typing import Any, Dict, List
from kairo_findings.models import Severity
from kairo_reports.models import ReportDocument, ReportFinding

SEVERITY_TO_SARIF_LEVEL = {
    Severity.CRITICAL: "error",
    Severity.HIGH: "error",
    Severity.MEDIUM: "warning",
    Severity.LOW: "note",
    Severity.INFORMATIONAL: "note",
}


def export_sarif(report: ReportDocument) -> Dict[str, Any]:
    """Export a ReportDocument as a schema-compliant SARIF 2.1.0 JSON dictionary."""
    rules_dict: Dict[str, Dict[str, Any]] = {}
    results: List[Dict[str, Any]] = []

    for f in report.findings:
        rule_id = f"KAIRO-{f.vulnerability_class.value}"

        # Register rule in driver if not present
        if rule_id not in rules_dict:
            rule_entry: Dict[str, Any] = {
                "id": rule_id,
                "name": f.title,
                "shortDescription": {"text": f.title},
                "fullDescription": {"text": f.plain_language_explanation},
                "help": {
                    "text": f"{f.plain_language_explanation}\n\nRemediation:\n{f.remediation_advice}",
                    "markdown": f"### Explanation\n{f.plain_language_explanation}\n\n### Remediation\n{f.remediation_advice}",
                },
                "properties": {
                    "problem.severity": f.severity.value.lower(),
                    "security-severity": "9.0" if f.severity in (Severity.CRITICAL, Severity.HIGH) else "5.0",
                },
            }
            if f.references:
                rule_entry["properties"]["cwe"] = [f.references.cwe_id]
                rule_entry["properties"]["tags"] = [f.references.owasp_category, f.references.cwe_id]

            rules_dict[rule_id] = rule_entry

        # Result locations
        locations: List[Dict[str, Any]] = []
        if f.location and f.location.file_path:
            norm_path = f.location.file_path.replace("\\", "/").lstrip("/")
            loc_entry: Dict[str, Any] = {
                "physicalLocation": {
                    "artifactLocation": {
                        "uri": norm_path,
                        "uriBaseId": "%SRCROOT%",
                    },
                    "region": {
                        "startLine": max(1, f.location.start_line),
                        "endLine": max(max(1, f.location.start_line), f.location.end_line),
                    },
                }
            }
            if f.location.snippet:
                loc_entry["physicalLocation"]["region"]["snippet"] = {"text": f.location.snippet}
            locations.append(loc_entry)

        # Build SARIF result
        res: Dict[str, Any] = {
            "ruleId": rule_id,
            "level": SEVERITY_TO_SARIF_LEVEL.get(f.severity, "warning"),
            "message": {
                "text": f"{f.title}: {f.plain_language_explanation}",
            },
            "locations": locations,
            "partialFingerprints": {
                "kairoFingerprint/v1": f.fingerprint,
            },
            "properties": {
                "vulnerabilityClass": f.vulnerability_class.value,
                "confidence": f.confidence.value,
                "severity": f.severity.value,
                "isAiAssisted": f.is_ai_assisted,
                "remediation": f.remediation_advice,
            },
        }

        if f.route_path:
            res["properties"]["routePath"] = f.route_path
            res["properties"]["routeMethod"] = f.route_method

        results.append(res)

    rules_list = list(rules_dict.values())

    sarif_log: Dict[str, Any] = {
        "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "KAIRO",
                        "semanticVersion": report.summary.kairo_version,
                        "informationUri": "https://kairo.security",
                        "rules": rules_list,
                    }
                },
                "invocations": [
                    {
                        "executionSuccessful": True,
                        "endTimeUtc": report.summary.scan_date,
                    }
                ],
                "results": results,
            }
        ],
    }

    return sarif_log
