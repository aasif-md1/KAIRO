"""Standardized error types for ModelClient adapters and logic review (TRD Section 8)."""


class ModelClientError(Exception):
    """Base exception for all model client errors."""
    pass


class ModelTimeoutError(ModelClientError):
    """Provider call timed out."""
    pass


class ModelRateLimitError(ModelClientError):
    """Provider rate limit or quota exceeded."""
    pass


class ModelRefusalError(ModelClientError):
    """Provider refused request (content policy, safety filter)."""
    pass


class ModelMalformedError(ModelClientError):
    """Provider returned malformed, unparseable, or non-conforming output."""
    pass


class ProviderGatedError(ModelClientError):
    """Requested provider is not permitted for the given data class (fail-closed gate)."""
    pass
