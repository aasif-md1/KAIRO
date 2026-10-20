"""Fail-closed provider gate by data class (TRD Section 8, M2-04)."""

from enum import Enum
from typing import Set
from kairo_model_client.errors import ProviderGatedError


class DataClass(str, Enum):
    BENCHMARK_OR_DEV = "benchmark_or_dev"
    USER_PRODUCTION = "user_production"


class ProviderGate:
    """Enforces fail-closed isolation of user code from unapproved LLM providers."""

    def __init__(
        self,
        approved_user_providers: Set[str] | None = None,
        user_logic_review_enabled: bool = False,
    ):
        self.approved_user_providers = approved_user_providers or set()
        self.user_logic_review_enabled = user_logic_review_enabled

    def validate_provider_access(self, provider: str, data_class: DataClass) -> None:
        """Validate whether provider is permitted to process source code of given data class."""
        if data_class == DataClass.BENCHMARK_OR_DEV:
            # Benchmark and internal development code can use any configured provider
            return

        if data_class == DataClass.USER_PRODUCTION:
            if not self.user_logic_review_enabled:
                raise ProviderGatedError(
                    "Logic review for user production code is disabled by security configuration."
                )
            if provider not in self.approved_user_providers:
                raise ProviderGatedError(
                    f"Provider '{provider}' has not passed compliance review (LR-14) "
                    "for user production code."
                )
