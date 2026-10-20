"""Token accounting and scan budget enforcement (FR-L9, TRD Section 8, M2-12)."""

DEFAULT_TOKEN_CEILING_PER_SCAN = 400_000


class TokenBudgetTracker:
    """Tracks cumulative prompt and completion tokens for a scan and enforces ceiling."""

    def __init__(self, ceiling: int = DEFAULT_TOKEN_CEILING_PER_SCAN):
        self.ceiling = ceiling
        self.total_prompt_tokens = 0
        self.total_completion_tokens = 0

    @property
    def total_tokens(self) -> int:
        return self.total_prompt_tokens + self.total_completion_tokens

    def has_budget(self, estimated_next_tokens: int = 1500) -> bool:
        """Check if remaining token budget can accommodate the next call."""
        return (self.total_tokens + estimated_next_tokens) <= self.ceiling

    def record_usage(self, prompt_tokens: int, completion_tokens: int) -> None:
        """Record consumed tokens from a completed model call."""
        self.total_prompt_tokens += prompt_tokens
        self.total_completion_tokens += completion_tokens
