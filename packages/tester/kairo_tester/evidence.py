"""Evidence collection, redaction, and response body truncation (FR-D12, TRD Section 9)."""

import json
import re
from typing import Any, Dict, Optional
import httpx

from kairo_findings.models import Evidence

MAX_RESPONSE_BODY_BYTES = 2048  # 2 KB cap per TRD Section 9

SENSITIVE_HEADER_KEYS = {
    "authorization",
    "cookie",
    "set-cookie",
    "x-api-key",
    "x-auth-token",
    "proxy-authorization",
}
SENSITIVE_FIELD_NAMES = {
    "password",
    "token",
    "secret",
    "api_key",
    "apikey",
    "access_token",
    "refresh_token",
    "private_key",
}


def sanitize_headers(headers: httpx.Headers | Dict[str, str]) -> Dict[str, str]:
    """Remove sensitive authentication and session headers."""
    sanitized: Dict[str, str] = {}
    for k, v in headers.items():
        if k.lower() in SENSITIVE_HEADER_KEYS:
            sanitized[k] = "<REDACTED>"
        else:
            sanitized[k] = v
    return sanitized


def mask_body_secrets(body_str: Optional[str]) -> Optional[str]:
    """Mask JSON or form fields resembling credentials while preserving test markers."""
    if not body_str:
        return None

    try:
        data = json.loads(body_str)
        if isinstance(data, dict):
            masked = dict(data)
            for k in masked:
                if any(sens in k.lower() for sens in SENSITIVE_FIELD_NAMES):
                    masked[k] = "<MASKED_CREDENTIAL>"
            return json.dumps(masked)
    except Exception:
        pass

    # Regex fallback for key=val
    masked_str = re.sub(
        r"""(?i)(password|secret|token|api_key)=([^&\s]+)""",
        r"\1=<MASKED_CREDENTIAL>",
        body_str,
    )
    return masked_str


def build_dynamic_evidence(
    description: str,
    request: httpx.Request,
    response: httpx.Response,
) -> Evidence:
    """Build redacted Evidence model for confirmed dynamic finding."""
    # Sanitize request details
    req_headers = sanitize_headers(request.headers)
    req_body_raw = request.content.decode("utf-8", errors="replace") if request.content else None
    req_body_masked = mask_body_secrets(req_body_raw)

    # Sanitize and truncate response details
    resp_text = response.text[:MAX_RESPONSE_BODY_BYTES]
    resp_body_masked = mask_body_secrets(resp_text)

    return Evidence(
        layer="dynamic",
        description=description,
        request_method=request.method,
        request_url=str(request.url),
        request_headers=req_headers,
        request_body=req_body_masked,
        response_status=response.status_code,
        response_body=resp_body_masked,
    )
