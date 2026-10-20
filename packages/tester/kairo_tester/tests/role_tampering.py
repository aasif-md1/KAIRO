"""FR-D8: Role tampering and privilege escalation dynamic testing."""

from typing import List
import httpx

from kairo_analysis.models import RouteInventoryRecord
from kairo_findings.fingerprint import compute_finding_fingerprint
from kairo_findings.models import (
    Confidence,
    FindingBase,
    Severity,
    VulnerabilityClass,
)
from kairo_findings.rubric import compute_severity
from kairo_tester.evidence import build_dynamic_evidence
from kairo_tester.rate_cap import RateLimiter


async def run_role_tampering_test(
    routes: List[RouteInventoryRecord],
    standard_user_client: httpx.AsyncClient,
    rate_limiter: RateLimiter,
) -> List[FindingBase]:
    """Test role tampering and access to administrative routes (FR-D8)."""
    findings: List[FindingBase] = []

    # 1. Probing administrator endpoints with standard user session
    admin_routes = [r for r in routes if "admin" in r.path.lower()]
    for route in admin_routes:
        if not await rate_limiter.acquire():
            break

        try:
            method = route.method.upper()
            if method == "GET":
                resp = await standard_user_client.get(route.path)
            elif method == "POST":
                resp = await standard_user_client.post(route.path, json={"role": "admin"})
            else:
                continue

            # Standard user should receive 401 or 403. If 2xx is returned, privilege check is missing!
            if 200 <= resp.status_code < 300:
                evidence = build_dynamic_evidence(
                    description=f"Standard user invoked administrative endpoint {method} {route.path} and received HTTP {resp.status_code}.",
                    request=resp.request,
                    response=resp,
                )

                fp = compute_finding_fingerprint(
                    vulnerability_class="V03",
                    target_path=route.path,
                    method=method,
                    rule_id="dynamic-admin-route-accessible",
                )

                severity = compute_severity(
                    vuln_class=VulnerabilityClass.V03,
                    confidence=Confidence.CONFIRMED,
                    has_write_impact=(method != "GET"),
                    is_admin_route=True,
                )

                finding = FindingBase(
                    vulnerability_class=VulnerabilityClass.V03,
                    title=f"Administrative Route Accessible to Standard Users ({method} {route.path})",
                    severity=severity,
                    confidence=Confidence.CONFIRMED,
                    plain_language_explanation=(
                        f"A standard user account without administrator privileges successfully called {method} {route.path} "
                        f"and received HTTP {resp.status_code}. The endpoint lacks role-based access control."
                    ),
                    remediation_advice="Enforce role verification middleware or check user.role == 'admin' before executing handler logic.",
                    fingerprint=fp,
                    route_path=route.path,
                    route_method=method,
                    is_ai_assisted=False,
                    evidence=[evidence],
                )
                findings.append(finding)

        except Exception:
            continue

    # 2. Profile role tampering: try patching profile with isAdmin=true
    candidate_profile_paths = ["/api/me", "/api/user", "/api/profile", "/api/users/me"]
    for path in candidate_profile_paths:
        if not await rate_limiter.acquire():
            break

        try:
            tamper_resp = await standard_user_client.patch(
                path,
                json={"role": "admin", "isAdmin": True, "permissions": ["admin", "all"]},
            )
            if 200 <= tamper_resp.status_code < 300:
                # Read profile back to verify if privilege field persisted
                get_profile = await standard_user_client.get(path)
                if get_profile.status_code == 200 and ('"admin"' in get_profile.text.lower() or 'true' in get_profile.text.lower()):
                    evidence = build_dynamic_evidence(
                        description=f"Mass assignment / role tampering permitted on {path}. Privileged role field persisted.",
                        request=tamper_resp.request,
                        response=tamper_resp,
                    )
                    fp = compute_finding_fingerprint(
                        vulnerability_class="V03",
                        target_path=path,
                        method="PATCH",
                        rule_id="dynamic-profile-role-tampering",
                    )
                    findings.append(
                        FindingBase(
                            vulnerability_class=VulnerabilityClass.V03,
                            title=f"Privilege Escalation via Role Tampering ({path})",
                            severity=Severity.CRITICAL,
                            confidence=Confidence.CONFIRMED,
                            plain_language_explanation=(
                                f"A standard user submitted 'role': 'admin' to {path} and the application accepted "
                                "the privileged field, elevating the caller's privileges."
                            ),
                            remediation_advice="Explicitly whitelist modifiable fields; never permit clients to bind authorization roles.",
                            fingerprint=fp,
                            route_path=path,
                            route_method="PATCH",
                            is_ai_assisted=False,
                            evidence=[evidence],
                        )
                    )
                    break
        except Exception:
            continue

    return findings
