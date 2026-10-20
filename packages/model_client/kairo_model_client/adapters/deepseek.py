"""DeepSeek adapter for V4 models using OpenAI-compatible chat completions (TRD Section 8, M2-02)."""

import json
from typing import Optional
import httpx

from kairo_model_client.errors import (
    ModelMalformedError,
    ModelRateLimitError,
    ModelRefusalError,
    ModelTimeoutError,
)
from kairo_model_client.models import ReviewRequest, ReviewResponse

DEFAULT_DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
VALID_V4_MODELS = {"deepseek-v4-flash", "deepseek-v4-pro"}


class DeepSeekAdapter:
    """Adapter for hosted DeepSeek API using explicit V4 model identifiers."""

    provider: str = "deepseek"

    def __init__(
        self,
        api_key: str,
        base_url: Optional[str] = None,
        client: Optional[httpx.AsyncClient] = None,
    ):
        self.api_key = api_key
        self.base_url = (base_url or DEFAULT_DEEPSEEK_BASE_URL).rstrip("/")
        self._client = client

    async def generate(self, request: ReviewRequest) -> ReviewResponse:
        # Validate model ID is explicit V4 model
        if request.model_id not in VALID_V4_MODELS and not request.model_id.startswith("deepseek-v4"):
            raise ValueError(
                f"Model identifier '{request.model_id}' must be an explicit V4 model "
                f"(e.g., 'deepseek-v4-flash' or 'deepseek-v4-pro'), never an alias."
            )

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": request.model_id,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
            "temperature": request.temperature,
            "max_tokens": request.max_output_tokens,
            "response_format": {"type": "json_object"},
        }

        url = f"{self.base_url}/chat/completions"

        async def _do_post(c: httpx.AsyncClient) -> httpx.Response:
            return await c.post(
                url,
                headers=headers,
                json=payload,
                timeout=request.timeout_s,
            )

        try:
            if self._client:
                resp = await _do_post(self._client)
            else:
                async with httpx.AsyncClient() as c:
                    resp = await _do_post(c)
        except (httpx.TimeoutException, httpx.ConnectTimeout, httpx.ReadTimeout) as e:
            raise ModelTimeoutError(f"DeepSeek API call timed out after {request.timeout_s}s: {e}") from e
        except httpx.HTTPError as e:
            raise ModelMalformedError(f"Network error communicating with DeepSeek API: {e}") from e

        # Error status code handling
        if resp.status_code == 429:
            raise ModelRateLimitError("DeepSeek rate limit exceeded (HTTP 429).")
        elif resp.status_code in (401, 403):
            raise ModelRefusalError(f"DeepSeek authorization/refusal error (HTTP {resp.status_code}): {resp.text}")
        elif resp.status_code != 200:
            raise ModelMalformedError(f"DeepSeek returned unexpected HTTP {resp.status_code}: {resp.text}")

        # Parse response body
        try:
            data = resp.json()
            choice = data["choices"][0]
            content = choice["message"]["content"]
            usage = data.get("usage", {})
            prompt_tokens = usage.get("prompt_tokens", 0)
            completion_tokens = usage.get("completion_tokens", 0)
            total_tokens = usage.get("total_tokens", prompt_tokens + completion_tokens)
        except Exception as e:
            raise ModelMalformedError(f"Failed to parse DeepSeek response payload: {e}") from e

        return ReviewResponse(
            raw_content=content,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            model_id=request.model_id,
            provider=self.provider,
        )
