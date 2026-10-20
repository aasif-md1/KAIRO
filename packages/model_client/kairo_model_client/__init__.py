"""KAIRO Model Client package: gated provider interface and AI-assisted logic review."""

from kairo_model_client.models import (
    LOGIC_REVIEW_JSON_SCHEMA,
    Message,
    ModelCitation,
    ModelClient,
    ModelVerdictOutput,
    ReviewRequest,
    ReviewResponse,
    VerdictType,
)
from kairo_model_client.errors import (
    ModelClientError,
    ModelMalformedError,
    ModelRateLimitError,
    ModelRefusalError,
    ModelTimeoutError,
    ProviderGatedError,
)
from kairo_model_client.gate import DataClass, ProviderGate
from kairo_model_client.redactor import Redactor
from kairo_model_client.prompts import PROMPT_VERSION, build_review_messages
from kairo_model_client.context import ContextAssembler, is_route_review_candidate
from kairo_model_client.accounting import TokenBudgetTracker
from kairo_model_client.cache import ResponseCache
from kairo_model_client.validator import (
    convert_verdict_to_finding,
    parse_and_validate_verdict,
    validate_citations,
)
from kairo_model_client.adapters.fake import DeterministicFakeAdapter
from kairo_model_client.adapters.deepseek import DeepSeekAdapter
from kairo_model_client.reviewer import LogicReviewer

__all__ = [
    "LOGIC_REVIEW_JSON_SCHEMA",
    "Message",
    "ModelCitation",
    "ModelClient",
    "ModelVerdictOutput",
    "ReviewRequest",
    "ReviewResponse",
    "VerdictType",
    "ModelClientError",
    "ModelMalformedError",
    "ModelRateLimitError",
    "ModelRefusalError",
    "ModelTimeoutError",
    "ProviderGatedError",
    "DataClass",
    "ProviderGate",
    "Redactor",
    "PROMPT_VERSION",
    "build_review_messages",
    "ContextAssembler",
    "is_route_review_candidate",
    "TokenBudgetTracker",
    "ResponseCache",
    "convert_verdict_to_finding",
    "parse_and_validate_verdict",
    "validate_citations",
    "DeterministicFakeAdapter",
    "DeepSeekAdapter",
    "LogicReviewer",
]
