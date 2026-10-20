"""Data models and Protocol definition for ModelClient (TRD Section 8)."""

from dataclasses import dataclass
from enum import Enum
from typing import Any, List, Optional, Protocol, runtime_checkable
from pydantic import BaseModel, Field


class VerdictType(str, Enum):
    MISSING_AUTHENTICATION = "missing_authentication"
    MISSING_OWNERSHIP_CHECK = "missing_ownership_check"
    MISSING_ROLE_CHECK = "missing_role_check"
    CLIENT_SIDE_ONLY = "client_side_only"
    MASS_ASSIGNMENT = "mass_assignment"
    SAFE = "safe"
    UNCERTAIN = "uncertain"


@dataclass(frozen=True)
class Message:
    role: str  # "system", "user", "assistant"
    content: str


@dataclass(frozen=True)
class ReviewRequest:
    model_id: str             # explicit identifier (e.g. deepseek-v4-flash, never an alias)
    prompt_version: str       # for example logic_review/v1
    messages: list[Message]
    json_schema: dict[str, Any]
    temperature: float = 0.0
    max_output_tokens: int = 1500
    timeout_s: float = 90.0


@dataclass(frozen=True)
class ReviewResponse:
    raw_content: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    model_id: str
    provider: str


@runtime_checkable
class ModelClient(Protocol):
    """Gated provider interface for logic review LLM calls."""

    provider: str

    async def generate(self, request: ReviewRequest) -> ReviewResponse:
        ...


class ModelCitation(BaseModel):
    file: str
    start_line: int
    end_line: int


class ModelVerdictOutput(BaseModel):
    """Schema returned by model for route authorization logic review (FR-L2, TRD Section 8)."""

    route_id: str
    verdict: VerdictType
    affected_resource: str
    missing_control: str
    explanation: str
    citations: List[ModelCitation] = Field(default_factory=list)


# JSON Schema specification passed in ReviewRequest
LOGIC_REVIEW_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "route_id": {"type": "string"},
        "verdict": {
            "type": "string",
            "enum": [
                "missing_authentication",
                "missing_ownership_check",
                "missing_role_check",
                "client_side_only",
                "mass_assignment",
                "safe",
                "uncertain",
            ],
        },
        "affected_resource": {"type": "string"},
        "missing_control": {"type": "string"},
        "explanation": {"type": "string"},
        "citations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file": {"type": "string"},
                    "start_line": {"type": "integer"},
                    "end_line": {"type": "integer"},
                },
                "required": ["file", "start_line", "end_line"],
            },
        },
    },
    "required": [
        "route_id",
        "verdict",
        "affected_resource",
        "missing_control",
        "explanation",
        "citations",
    ],
    "additionalProperties": False,
}
