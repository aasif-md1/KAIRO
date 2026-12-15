"""Active dynamic security probes for CORS (V10), SQL error leakage (V08), and debug/stack-trace exposure (V13)."""

import re
from typing import List
import httpx

from kairo_analysis.models import RouteInventoryRecord
from kairo_findings.fingerprint import compute_finding_fingerprint
from kairo_findings.models import Confidence, FindingBase, Severity, VulnerabilityClass
from kairo_tester.evidence import build_dynamic_evidence
from kairo_tester.rate_cap import RateLimiter

_SQL_ERROR_PATTERNS = re.compile(
    r"(sql syntax|mysql|mysqli|pg::syntaxerror|psycopg2|sqlite3\.operationalerror|"
    r"unterminated quoted string|ora-\d{5}|odbc|syntax error at or near|you have an error in your sql)",
    re.IGNORECASE,
)

_DEBUG_LEAK_PATTERNS = re.compile(
    r"(traceback \(most recent call last\)|werkzeug|django\.core\.exceptions|"
    r"referenceerror:|typeerror:|express.*stack|node_modules/.*:\d+:\d+)",
    re.IGNORECASE,
)


async def run_security_probes(
    routes: List[RouteInventoryRecord],
    client: httpx.AsyncClient,
    rate_limiter: RateLimiter,
) -> tuple[List[FindingBase], int]:
    """Run active CORS, SQL error-based injection, and debug-leak probes across discovered routes.

    Returns:
        (findings, probed_route_count)
    """
    findings: List[FindingBase] = []
    probed_routes = 0
    seen_cors = False
    seen_sqli_paths: set[str] = set()
    seen_debug_paths: set[str] = set()

    for route in routes:
        probed_routes += 1
        test_path = re.sub(r":([a-zA-Z_][a-zA-Z0-9_]*)", "1", route.path)
        test_path = re.sub(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}", "1", test_path)

        # 1. Permissive CORS with credentials probe (V10)
        if not seen_cors and await rate_limiter.acquire():
            evil_origin = "https://evil.kairo-audit.invalid"
            try:
                resp = await client.request(
                    route.method.upper(),
                    test_path,
                    headers={"Origin": evil_origin},
                )
                acao = resp.headers.get("access-control-allow-origin", "")
                acac = resp.headers.get("access-control-allow-credentials", "").lower()
                if (acao == evil_origin or acao == "*") and acac == "true":
                    seen_cors = True
                    ev = build_dynamic_evidence(
                        description=f"Server reflected arbitrary Origin '{evil_origin}' with Access-Control-Allow-Credentials: true.",
                        request=resp.request,
                        response=resp,
                    )
                    findings.append(
                        FindingBase(
                            vulnerability_class=VulnerabilityClass.V10,
                            title="Permissive CORS Reflecting Untrusted Origin with Credentials",
                            severity=Severity.HIGH,
                            confidence=Confidence.CONFIRMED,
                            plain_language_explanation=(
                                f"The endpoint {route.method} {route.path} reflects an arbitrary untrusted Origin "
                                "while allowing credentials, enabling cross-origin authenticated data theft."
                            ),
                            remediation_advice=(
                                "Restrict Access-Control-Allow-Origin to an explicit allowlist of trusted origins "
                                "and never combine wildcard or reflected origins with Access-Control-Allow-Credentials: true."
                            ),
                            framework=route.framework.value,
                            fingerprint=compute_finding_fingerprint(
                                vulnerability_class=VulnerabilityClass.V10.value,
                                target_path=route.path,
                                method=route.method,
                            ),
                            route_path=route.path,
                            route_method=route.method,
                            evidence=[ev],
                        )
                    )
            except httpx.HTTPError:
                pass

        # 2. Error-based SQLi & Debug Stack-Trace Probe (V08 / V13)
        if route.path not in seen_sqli_paths and await rate_limiter.acquire():
            probe_payload = "' OR '1'='1"
            try:
                if route.method.upper() in ("GET", "HEAD", "DELETE"):
                    resp = await client.request(
                        route.method.upper(),
                        test_path,
                        params={"id": probe_payload, "q": probe_payload},
                    )
                else:
                    resp = await client.request(
                        route.method.upper(),
                        test_path,
                        json={"id": probe_payload, "query": probe_payload, "email": probe_payload},
                    )

                body = resp.text[:2000]
                if _SQL_ERROR_PATTERNS.search(body):
                    seen_sqli_paths.add(route.path)
                    ev = build_dynamic_evidence(
                        description="Database SQL syntax error leaked in HTTP response when probing with SQL metacharacters.",
                        request=resp.request,
                        response=resp,
                    )
                    findings.append(
                        FindingBase(
                            vulnerability_class=VulnerabilityClass.V08,
                            title="SQL Injection / Database Error Leakage Detected Dynamically",
                            severity=Severity.CRITICAL,
                            confidence=Confidence.CONFIRMED,
                            plain_language_explanation=(
                                f"Probing {route.method} {route.path} with SQL syntax characters triggered a raw database error "
                                "in the response, indicating unsanitized query construction."
                            ),
                            remediation_advice="Use parameterized queries / prepared statements and suppress raw database error messages.",
                            framework=route.framework.value,
                            fingerprint=compute_finding_fingerprint(
                                vulnerability_class=VulnerabilityClass.V08.value,
                                target_path=route.path,
                                method=route.method,
                            ),
                            route_path=route.path,
                            route_method=route.method,
                            evidence=[ev],
                        )
                    )
                elif resp.status_code >= 500 and route.path not in seen_debug_paths and _DEBUG_LEAK_PATTERNS.search(body):
                    seen_debug_paths.add(route.path)
                    ev = build_dynamic_evidence(
                        description="Verbose stack trace or framework debug output exposed in 5xx response.",
                        request=resp.request,
                        response=resp,
                    )
                    findings.append(
                        FindingBase(
                            vulnerability_class=VulnerabilityClass.V13,
                            title="Verbose Stack Trace / Debug Mode Exposed on Error",
                            severity=Severity.MEDIUM,
                            confidence=Confidence.CONFIRMED,
                            plain_language_explanation=(
                                f"{route.method} {route.path} returned an unhandled error containing internal stack traces or file paths."
                            ),
                            remediation_advice="Disable debug mode in production and return generic error payloads for 500 responses.",
                            framework=route.framework.value,
                            fingerprint=compute_finding_fingerprint(
                                vulnerability_class=VulnerabilityClass.V13.value,
                                target_path=route.path,
                                method=route.method,
                            ),
                            route_path=route.path,
                            route_method=route.method,
                            evidence=[ev],
                        )
                    )
            except httpx.HTTPError:
                pass

    return findings, probed_routes
