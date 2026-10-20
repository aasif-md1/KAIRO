"""Logic review orchestrator: context assembly, redaction, provider invocation, and finding validation (TRD Section 8)."""

import logging
from pathlib import Path
from typing import List, Optional
from kairo_analysis.models import RouteInventoryRecord
from kairo_findings.models import FindingBase
from kairo_model_client.accounting import TokenBudgetTracker
from kairo_model_client.cache import ResponseCache, compute_cache_key
from kairo_model_client.context import ContextAssembler, is_route_review_candidate
from kairo_model_client.errors import ModelClientError, ModelMalformedError
from kairo_model_client.gate import DataClass, ProviderGate
from kairo_model_client.models import (
    LOGIC_REVIEW_JSON_SCHEMA,
    ModelClient,
    ReviewRequest,
)
from kairo_model_client.prompts import PROMPT_VERSION, build_review_messages
from kairo_model_client.redactor import Redactor
from kairo_model_client.validator import (
    convert_verdict_to_finding,
    parse_and_validate_verdict,
)

logger = logging.getLogger("kairo.model_client.reviewer")


class LogicReviewer:
    """Orchestrates route authorization logic review using a gated ModelClient."""

    def __init__(
        self,
        client: ModelClient,
        gate: Optional[ProviderGate] = None,
        cache: Optional[ResponseCache] = None,
        budget_tracker: Optional[TokenBudgetTracker] = None,
        model_id: str = "deepseek-v4-flash",
    ):
        self.client = client
        self.gate = gate or ProviderGate()
        self.cache = cache or ResponseCache()
        self.budget_tracker = budget_tracker or TokenBudgetTracker()
        self.model_id = model_id

    async def review_routes(
        self,
        routes: List[RouteInventoryRecord],
        project_root: Path,
        data_class: DataClass = DataClass.BENCHMARK_OR_DEV,
        framework: Optional[str] = None,
    ) -> List[FindingBase]:
        """Audit all qualified candidate routes and return validated findings."""
        # Validate provider access against data class gate
        self.gate.validate_provider_access(self.client.provider, data_class)

        assembler = ContextAssembler(project_root)
        findings: List[FindingBase] = []

        for route in routes:
            if not is_route_review_candidate(route):
                continue

            # Check token budget ceiling (FR-L9)
            if not self.budget_tracker.has_budget():
                logger.warning("Token ceiling reached for scan; skipping remaining routes.")
                break

            ctx = assembler.assemble_context(route)
            if not ctx:
                continue

            # Redact secrets, PII, and connection strings
            redactor = Redactor()
            redacted_context = redactor.redact(ctx.full_context_text)

            # Check cache
            cache_key = compute_cache_key(redacted_context, PROMPT_VERSION, self.model_id)
            cached_resp = self.cache.get(cache_key)

            if cached_resp:
                raw_content = cached_resp.raw_content
            else:
                messages, _ = build_review_messages(ctx.route_id, redacted_context)
                req = ReviewRequest(
                    model_id=self.model_id,
                    prompt_version=PROMPT_VERSION,
                    messages=messages,
                    json_schema=LOGIC_REVIEW_JSON_SCHEMA,
                    temperature=0.0,
                )

                try:
                    resp = await self.client.generate(req)
                except ModelClientError as e:
                    logger.warning("Logic review failed for route %s: %s", ctx.route_id, e)
                    continue

                # Record token usage and cache response
                self.budget_tracker.record_usage(resp.prompt_tokens, resp.completion_tokens)
                self.cache.set(cache_key, resp)
                raw_content = resp.raw_content

            # Parse and validate output schema (FR-L2)
            try:
                verdict_output = parse_and_validate_verdict(raw_content)
            except ModelMalformedError as e:
                logger.warning("Model output was malformed for route %s: %s; retrying once", ctx.route_id, e)
                # Retry once per specification
                try:
                    retry_resp = await self.client.generate(req)
                    self.budget_tracker.record_usage(retry_resp.prompt_tokens, retry_resp.completion_tokens)
                    verdict_output = parse_and_validate_verdict(retry_resp.raw_content)
                except Exception:
                    logger.warning("Discarding malformed verdict for route %s after failed retry.", ctx.route_id)
                    continue

            # Validate citations and convert to finding (FR-L3, FR-L6)
            finding = convert_verdict_to_finding(verdict_output, ctx.all_valid_lines, framework)
            if finding:
                findings.append(finding)

        return findings
