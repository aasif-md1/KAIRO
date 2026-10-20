"""Deterministic fake adapter for unit testing and CI benchmarks (M2-03)."""

import json
from typing import Callable, Dict, Optional
from kairo_model_client.errors import (
    ModelMalformedError,
    ModelRateLimitError,
    ModelTimeoutError,
)
from kairo_model_client.models import ReviewRequest, ReviewResponse


class DeterministicFakeAdapter:
    """Mock ModelClient provider returning deterministic responses for tests."""

    provider: str = "fake"

    def __init__(
        self,
        canned_responses: Optional[Dict[str, str]] = None,
        default_verdict: str = "safe",
        error_trigger: Optional[Callable[[ReviewRequest], Optional[Exception]]] = None,
    ):
        self.canned_responses = canned_responses or {}
        self.default_verdict = default_verdict
        self.error_trigger = error_trigger
        self.call_history: list[ReviewRequest] = []

    async def generate(self, request: ReviewRequest) -> ReviewResponse:
        self.call_history.append(request)

        # Check error trigger
        if self.error_trigger:
            err = self.error_trigger(request)
            if err:
                raise err

        # Extract user message content
        user_msg = next((m.content for m in request.messages if m.role == "user"), "")

        # Check canned responses by route string match
        raw_output = None
        for key, resp in self.canned_responses.items():
            if key in user_msg:
                raw_output = resp
                break

        if not raw_output:
            # Generate deterministic fallback schema
            raw_output = json.dumps(
                {
                    "route_id": "GET /api/test",
                    "verdict": self.default_verdict,
                    "affected_resource": "test_resource",
                    "missing_control": "No flaw identified in deterministic test runner.",
                    "explanation": "Access control logic verified safe.",
                    "citations": [],
                }
            )

        return ReviewResponse(
            raw_content=raw_output,
            prompt_tokens=len(user_msg) // 4,
            completion_tokens=len(raw_output) // 4,
            total_tokens=(len(user_msg) + len(raw_output)) // 4,
            model_id=request.model_id,
            provider=self.provider,
        )
