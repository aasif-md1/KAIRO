"""Response caching by context hash (TRD Section 8, M2-13)."""

import hashlib
from typing import Dict, Optional
from kairo_model_client.models import ReviewResponse


def compute_cache_key(redacted_context: str, prompt_version: str, model_id: str) -> str:
    """Compute SHA-256 cache key from context, prompt version, and explicit model ID."""
    hasher = hashlib.sha256()
    hasher.update(prompt_version.encode("utf-8"))
    hasher.update(b"::")
    hasher.update(model_id.encode("utf-8"))
    hasher.update(b"::")
    hasher.update(redacted_context.encode("utf-8"))
    return hasher.hexdigest()


class ResponseCache:
    """In-memory or project-scoped cache for logic review responses."""

    def __init__(self):
        self._entries: Dict[str, ReviewResponse] = {}

    def get(self, key: str) -> Optional[ReviewResponse]:
        return self._entries.get(key)

    def set(self, key: str, response: ReviewResponse) -> None:
        self._entries[key] = response

    def clear(self) -> None:
        self._entries.clear()
