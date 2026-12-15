"""Orchestrator for the dynamic testing driver across all 5 phases (TRD Section 9)."""

import logging
from typing import List, Optional
import httpx

from kairo_analysis.models import RouteInventoryRecord
from kairo_findings.models import FindingBase
from kairo_tester.baseline import BaselineManager
from kairo_tester.cleanup import cleanup_test_records
from kairo_tester.discovery import EndpointDiscovery
from kairo_tester.models import DynamicTestConfig, DynamicTestResult
from kairo_tester.rate_cap import RateLimiter
from kairo_tester.sessions import SessionManager
from kairo_tester.cleanup import cleanup_test_records
from kairo_tester.discovery import EndpointDiscovery
from kairo_tester.models import DynamicTestConfig, DynamicTestResult
from kairo_tester.rate_cap import RateLimiter
from kairo_tester.sessions import SessionManager
from kairo_tester.tests.cross_account import run_cross_account_test
from kairo_tester.tests.open_routes import run_open_routes_test
from kairo_tester.tests.rate_limit import run_rate_limiting_test
from kairo_tester.tests.role_tampering import run_role_tampering_test
from kairo_tester.tests.security_probes import run_security_probes

logger = logging.getLogger("kairo.tester.driver")


class DynamicTestDriver:
    """Executes the 5-phase dynamic sandbox test procedure against running applications."""

    def __init__(self, config: DynamicTestConfig, transport: Optional[httpx.AsyncBaseTransport] = None):
        self.config = config
        self.transport = transport
        self.rate_limiter = RateLimiter(
            rate=config.requests_per_second,
            max_requests=config.max_requests,
        )
        self.sessions = SessionManager(config.base_url, self.rate_limiter, transport=self.transport)
        self.baseline = BaselineManager(self.rate_limiter)

    async def execute(
        self,
        routes: List[RouteInventoryRecord],
        client: Optional[httpx.AsyncClient] = None,
    ) -> DynamicTestResult:
        """Run all five phases of dynamic testing."""
        result = DynamicTestResult()
        findings: List[FindingBase] = []

        try:
            # Phase 0: Authenticate sessions
            logger.info("Starting Phase 0: Sessions authentication")
            for account in self.config.accounts:
                success = await self.sessions.authenticate_account(account)
                if success:
                    result.sessions_established.append(account.id)
                else:
                    logger.warning("Failed to authenticate session for account '%s'", account.id)

            # Client for unauthenticated probes
            anon_client = client or httpx.AsyncClient(
                base_url=self.config.base_url,
                transport=self.transport,
                timeout=self.config.timeout_s,
            )

            # Phase 1: Endpoint discovery
            logger.info("Starting Phase 1: Endpoint discovery")
            discovery = EndpointDiscovery(routes, self.config.base_url)

            # Phase 2: Baseline record creation (Account A)
            logger.info("Starting Phase 2: Baseline record creation")
            client_a = self.sessions.get_client("user_a")
            if client_a:
                for r in routes:
                    rec = await self.baseline.create_baseline_for_route(r, client_a)
                    if rec:
                        discovery.record_identifier(rec.record_id)
                result.baseline_records_count = len(self.baseline.created_records)

            # Phase 3: Tests execution
            logger.info("Starting Phase 3: Tests")

            # 3.1 Open routes test (FR-D6)
            open_findings = await run_open_routes_test(
                routes=routes,
                public_routes=set(self.config.public_routes),
                anon_client=anon_client,
                rate_limiter=self.rate_limiter,
            )
            findings.extend(open_findings)

            # 3.2 Cross-account access test (FR-D7)
            client_b = self.sessions.get_client("user_b")
            if client_a and client_b and self.baseline.created_records:
                idor_findings = await run_cross_account_test(
                    records_created_by_a=self.baseline.created_records,
                    client_b=client_b,
                    client_a=client_a,
                    rate_limiter=self.rate_limiter,
                )
                findings.extend(idor_findings)

            # 3.3 Role tampering test (FR-D8)
            standard_client = client_a or client_b or anon_client
            role_findings = await run_role_tampering_test(
                routes=routes,
                standard_user_client=standard_client,
                rate_limiter=self.rate_limiter,
            )
            findings.extend(role_findings)

            # 3.4 Missing rate limiting test (FR-D9)
            login_acc = next((a for a in self.config.accounts if a.login_path), None)
            if login_acc:
                rl_findings = await run_rate_limiting_test(
                    account=login_acc,
                    client=anon_client,
                    rate_limiter=self.rate_limiter,
                )
                findings.extend(rl_findings)

            # 3.5 Active CORS, SQLi error-leak, and debug-trace probes
            probe_client = client_a or anon_client
            probe_findings, probed_count = await run_security_probes(
                routes=routes,
                client=probe_client,
                rate_limiter=self.rate_limiter,
            )
            findings.extend(probe_findings)
            result.routes_total = len(routes)
            result.routes_probed = probed_count
            result.coverage_percent = round((probed_count / len(routes)) * 100.0, 2) if routes else 0.0

            # Phase 5: Cleanup created records (FR-D10)
            if client_a and self.baseline.created_records:
                logger.info("Starting Phase 5: Cleanup")
                await cleanup_test_records(
                    records=self.baseline.created_records,
                    client_a=client_a,
                    rate_limiter=self.rate_limiter,
                )

        finally:
            result.request_count = self.rate_limiter.requests_sent
            result.findings = findings
            await self.sessions.close_all()
            if not client:
                await anon_client.aclose()

        return result
