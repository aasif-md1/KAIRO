"""FR-D7: Cross-account object access testing (IDOR / BOLA) using dual-role sessions."""

from typing import List
import httpx

from kairo_findings.fingerprint import compute_finding_fingerprint
from kairo_findings.models import (
    Confidence,
    FindingBase,
    Severity,
    VulnerabilityClass,
)
from kairo_findings.rubric import compute_severity
from kairo_tester.evidence import build_dynamic_evidence
from kairo_tester.models import BaselineRecord
from kairo_tester.rate_cap import RateLimiter


async def run_cross_account_test(
    records_created_by_a: List[BaselineRecord],
    client_b: httpx.AsyncClient,
    client_a: httpx.AsyncClient,
    rate_limiter: RateLimiter,
) -> List[FindingBase]:
    """Test whether User B can read or mutate User A's baseline records (FR-D7)."""
    findings: List[FindingBase] = []

    for record in records_created_by_a:
        # 1. Read Test: User B attempts to read User A's record
        if not await rate_limiter.acquire():
            break

        try:
            resp_b = await client_b.get(record.read_uri)
            # Check if User B received 2xx AND User A's unique marker appears in User B's response
            if 200 <= resp_b.status_code < 300 and record.marker in resp_b.text:
                evidence = build_dynamic_evidence(
                    description=(
                        f"Cross-account read confirmed: User B accessed User A's {record.resource_type} "
                        f"at {record.read_uri} and observed User A's unique test marker."
                    ),
                    request=resp_b.request,
                    response=resp_b,
                )

                fp = compute_finding_fingerprint(
                    vulnerability_class="V02",
                    target_path=record.read_uri,
                    method="GET",
                    rule_id="dynamic-idor-read",
                )

                severity = compute_severity(
                    vuln_class=VulnerabilityClass.V02,
                    confidence=Confidence.CONFIRMED,
                    has_write_impact=False,
                    is_admin_route=False,
                )

                finding = FindingBase(
                    vulnerability_class=VulnerabilityClass.V02,
                    title=f"Cross-Account Data Leakage (IDOR on {record.read_uri})",
                    severity=severity,
                    confidence=Confidence.CONFIRMED,
                    plain_language_explanation=(
                        f"User B was able to read a private {record.resource_type} owned by User A at {record.read_uri}. "
                        "The application fails to verify tenant/owner authorization when resolving the object by ID."
                    ),
                    remediation_advice="Enforce tenant isolation by checking that the record's user_id matches the authenticated session user.",
                    fingerprint=fp,
                    route_path=record.read_uri,
                    route_method="GET",
                    is_ai_assisted=False,
                    evidence=[evidence],
                )
                findings.append(finding)
                continue

            # 2. Mutation Test: User B attempts to overwrite User A's record
            if record.update_uri and await rate_limiter.acquire():
                tamper_marker = f"TAMPERED_BY_B_{record.marker}"
                tamper_payload = {"title": tamper_marker, "name": tamper_marker, "description": tamper_marker}
                put_resp_b = await client_b.put(record.update_uri, json=tamper_payload)

                if 200 <= put_resp_b.status_code < 300:
                    # Verify if tamper succeeded by reading back as A
                    verify_resp_a = await client_a.get(record.read_uri)
                    if tamper_marker in verify_resp_a.text:
                        evidence = build_dynamic_evidence(
                            description=(
                                f"Cross-account write confirmed: User B modified User A's {record.resource_type} "
                                f"at {record.update_uri}."
                            ),
                            request=put_resp_b.request,
                            response=put_resp_b,
                        )

                        fp = compute_finding_fingerprint(
                            vulnerability_class="V02",
                            target_path=record.update_uri,
                            method="PUT",
                            rule_id="dynamic-idor-write",
                        )

                        severity = compute_severity(
                            vuln_class=VulnerabilityClass.V02,
                            confidence=Confidence.CONFIRMED,
                            has_write_impact=True,
                            is_admin_route=False,
                        )

                        finding = FindingBase(
                            vulnerability_class=VulnerabilityClass.V02,
                            title=f"Cross-Account Mutation Flaw (IDOR on {record.update_uri})",
                            severity=severity,
                            confidence=Confidence.CONFIRMED,
                            plain_language_explanation=(
                                f"User B successfully modified User A's record at {record.update_uri}. "
                                "Any user can overwrite data belonging to other users by changing the ID."
                            ),
                            remediation_advice="Verify object ownership before permitting update or modification operations.",
                            fingerprint=fp,
                            route_path=record.update_uri,
                            route_method="PUT",
                            is_ai_assisted=False,
                            evidence=[evidence],
                        )
                        findings.append(finding)

        except Exception:
            continue

    return findings
