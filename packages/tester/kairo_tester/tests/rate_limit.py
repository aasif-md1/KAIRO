"""FR-D9: Rate limiting dynamic testing on login endpoints."""

import asyncio
from typing import List, Optional
import httpx

from kairo_findings.fingerprint import compute_finding_fingerprint
from kairo_findings.models import (
    Confidence,
    FindingBase,
    Severity,
    VulnerabilityClass,
)
from kairo_tester.evidence import build_dynamic_evidence
from kairo_tester.models import AccountConfig
from kairo_tester.rate_cap import RateLimiter


async def run_rate_limiting_test(
    account: Optional[AccountConfig],
    client: httpx.AsyncClient,
    rate_limiter: RateLimiter,
) -> List[FindingBase]:
    """Send burst of failed authentication requests to verify rate limiting on login (FR-D9)."""
    if not account or not account.login_path:
        return []

    findings: List[FindingBase] = []
    login_path = account.login_path
    bad_payload = dict(account.fields)
    # Inject wrong password
    for k in bad_payload:
        if "pass" in k.lower():
            bad_payload[k] = "invalid_password_attempt"

    got_429 = False
    last_resp: Optional[httpx.Response] = None

    # Send 15 rapid failed requests
    for _ in range(15):
        if not await rate_limiter.acquire():
            break
        try:
            resp = await client.post(login_path, json=bad_payload)
            last_resp = resp
            if resp.status_code == 429:
                got_429 = True
                break
        except Exception:
            continue

    if not got_429 and last_resp is not None:
        evidence = build_dynamic_evidence(
            description=f"Rapid brute-force probe of 15 attempts against {login_path} was not rate-limited (HTTP {last_resp.status_code}).",
            request=last_resp.request,
            response=last_resp,
        )

        fp = compute_finding_fingerprint(
            vulnerability_class="V09",
            target_path=login_path,
            method="POST",
            rule_id="dynamic-missing-rate-limit",
        )

        finding = FindingBase(
            vulnerability_class=VulnerabilityClass.V09,
            title=f"Missing Rate Limiting on Authentication Endpoint ({login_path})",
            severity=Severity.MEDIUM,
            confidence=Confidence.CONFIRMED,
            plain_language_explanation=(
                f"The login endpoint at {login_path} did not throttle or reject a burst of repeated failed login attempts. "
                "Attackers can brute-force credentials without experiencing rate limits (HTTP 429) or lockout delays."
            ),
            remediation_advice="Implement rate limiting middleware or IP/account-based throttling on authentication endpoints.",
            fingerprint=fp,
            route_path=login_path,
            route_method="POST",
            is_ai_assisted=False,
            evidence=[evidence],
        )
        findings.append(finding)

    return findings
