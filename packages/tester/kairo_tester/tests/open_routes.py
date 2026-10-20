"""FR-D6: Unauthenticated access testing for open write and sensitive read routes."""

from typing import List, Set
import httpx

from kairo_analysis.models import RouteInventoryRecord
from kairo_findings.fingerprint import compute_finding_fingerprint
from kairo_findings.models import (
    CodeLocation,
    Confidence,
    FindingBase,
    Severity,
    VulnerabilityClass,
)
from kairo_findings.rubric import compute_severity
from kairo_tester.evidence import build_dynamic_evidence
from kairo_tester.rate_cap import RateLimiter


async def run_open_routes_test(
    routes: List[RouteInventoryRecord],
    public_routes: Set[str],
    anon_client: httpx.AsyncClient,
    rate_limiter: RateLimiter,
) -> List[FindingBase]:
    """Exercise routes without credentials to detect missing authentication (FR-D6)."""
    findings: List[FindingBase] = []

    for route in routes:
        # Skip user-declared public routes and common public endpoints
        norm_path = route.path.rstrip("/")
        if any(norm_path == p.rstrip("/") for p in public_routes):
            continue
        if any(p in norm_path.lower() for p in ["/login", "/register", "/signup", "/health", "/favicon.ico"]):
            continue

        if not await rate_limiter.acquire():
            break

        try:
            # Send unauthenticated request
            method = route.method.upper()
            if method == "GET":
                resp = await anon_client.get(route.path)
            elif method == "POST":
                resp = await anon_client.post(route.path, json={"test": "unauth_probe"})
            elif method in ("PUT", "PATCH"):
                resp = await anon_client.request(method, route.path, json={"test": "unauth_probe"})
            elif method == "DELETE":
                resp = await anon_client.delete(route.path)
            else:
                continue

            # Check if route responded with 2xx status (unauthenticated access permitted)
            if 200 <= resp.status_code < 300:
                # For GET routes, verify body is not empty/trivial
                if method == "GET" and len(resp.text.strip()) < 5:
                    continue

                evidence = build_dynamic_evidence(
                    description=f"Endpoint {method} {route.path} succeeded with HTTP {resp.status_code} without authentication.",
                    request=resp.request,
                    response=resp,
                )

                fp = compute_finding_fingerprint(
                    vulnerability_class="V01",
                    target_path=route.path,
                    method=method,
                    rule_id="dynamic-open-route",
                )

                severity = compute_severity(
                    vuln_class=VulnerabilityClass.V01,
                    confidence=Confidence.CONFIRMED,
                    has_write_impact=(method in ("POST", "PUT", "PATCH", "DELETE")),
                    is_admin_route=("admin" in route.path.lower()),
                )

                location = (
                    CodeLocation(
                        file_path=route.handler_file,
                        start_line=route.start_line,
                        end_line=route.end_line,
                        snippet=f"Handler: {route.handler_name}",
                    )
                    if route.handler_file
                    else None
                )

                finding = FindingBase(
                    vulnerability_class=VulnerabilityClass.V01,
                    title=f"Open Route Permitted Without Authentication ({method} {route.path})",
                    severity=severity,
                    confidence=Confidence.CONFIRMED,
                    plain_language_explanation=(
                        f"The route {method} {route.path} responded successfully with HTTP {resp.status_code} "
                        f"to an unauthenticated request. Sensitive operations and data must require authentication."
                    ),
                    remediation_advice="Add authentication middleware or dependency to enforce session validation.",
                    fingerprint=fp,
                    location=location,
                    route_path=route.path,
                    route_method=method,
                    is_ai_assisted=False,
                    evidence=[evidence],
                )
                findings.append(finding)

        except Exception:
            continue

    return findings
