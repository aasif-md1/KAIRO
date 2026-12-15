"""Domain models and configuration schemas for dynamic sandbox testing (TRD Section 9)."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from kairo_findings.models import FindingBase


class AccountConfig(BaseModel):
    """Synthetic test account configuration (FR-D4, US-04)."""

    id: str  # "user_a", "user_b", "admin"
    role: str = "user"  # "user", "admin"
    login_type: str = "json"  # "json", "form", "bearer"
    login_path: Optional[str] = None
    fields: Dict[str, str] = Field(default_factory=dict)
    token: Optional[str] = None
    session_cookies: Dict[str, str] = Field(default_factory=dict)
    custom_headers: Dict[str, str] = Field(default_factory=dict)


class DynamicTestConfig(BaseModel):
    """Dynamic testing driver configuration."""

    base_url: str
    accounts: List[AccountConfig] = Field(default_factory=list)
    public_routes: List[str] = Field(
        default_factory=lambda: ["/", "/api/health", "/health", "/api/auth/login", "/api/auth/register"]
    )
    max_requests: int = 2000
    requests_per_second: float = 20.0
    timeout_s: float = 10.0
    marker_prefix: str = "KAIRO_AUDIT_MARKER"


@dataclass
class BaselineRecord:
    """Record created by Account A during Phase 2 (FR-D7)."""

    resource_type: str
    record_id: str
    marker: str
    read_uri: str
    update_uri: Optional[str] = None
    delete_uri: Optional[str] = None
    created_payload: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DynamicTestResult:
    """Summary and findings produced by the dynamic test driver."""

    findings: List[FindingBase] = field(default_factory=list)
    request_count: int = 0
    sessions_established: List[str] = field(default_factory=list)
    baseline_records_count: int = 0
    routes_total: int = 0
    routes_probed: int = 0
    coverage_percent: float = 0.0
    errors: List[str] = field(default_factory=list)
