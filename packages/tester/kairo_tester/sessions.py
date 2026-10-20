"""Phase 0: Session management and authentication recipe execution (FR-D4, TRD Section 9)."""

import re
from typing import Dict, Optional
import httpx

from kairo_tester.models import AccountConfig
from kairo_tester.rate_cap import RateLimiter


class SessionManager:
    """Authenticates synthetic test accounts (JSON, Form, Bearer) and maintains cookies/tokens."""

    def __init__(
        self,
        base_url: str,
        rate_limiter: RateLimiter,
        client: Optional[httpx.AsyncClient] = None,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.rate_limiter = rate_limiter
        self.transport = transport
        if client:
            self.client = client
            if not self.transport and hasattr(client, "_transport"):
                self.transport = client._transport
        else:
            self.client = httpx.AsyncClient(
                base_url=self.base_url,
                transport=self.transport,
                timeout=10.0,
                follow_redirects=True,
            )
        # Account ID -> httpx.AsyncClient configured with session
        self.session_clients: Dict[str, httpx.AsyncClient] = {}

    async def authenticate_account(self, account: AccountConfig) -> bool:
        """Execute authentication flow for account and store authenticated client."""
        # Bearer token directly supplied
        if account.login_type == "bearer" and account.token:
            headers = {"Authorization": f"Bearer {account.token}", **account.custom_headers}
            self.session_clients[account.id] = httpx.AsyncClient(
                base_url=self.base_url,
                transport=self.transport,
                headers=headers,
                timeout=10.0,
                follow_redirects=True,
            )
            return True

        if not account.login_path:
            return False

        login_url = account.login_path if account.login_path.startswith("http") else f"{self.base_url}{account.login_path}"
        session_client = httpx.AsyncClient(
            base_url=self.base_url,
            transport=self.transport,
            timeout=10.0,
            follow_redirects=True,
        )

        if not await self.rate_limiter.acquire():
            return False

        try:
            if account.login_type == "json":
                resp = await session_client.post(login_url, json=account.fields, headers=account.custom_headers)
                if resp.status_code in (200, 201, 204):
                    # Check for token in response JSON if not set as cookie
                    try:
                        data = resp.json()
                        token = data.get("token") or data.get("accessToken") or data.get("access_token")
                        if token:
                            session_client.headers["Authorization"] = f"Bearer {token}"
                    except Exception:
                        pass
                    self.session_clients[account.id] = session_client
                    return True

            elif account.login_type == "form":
                # Pre-fetch login form to extract CSRF token if present
                get_resp = await session_client.get(login_url)
                csrf_token = None
                if get_resp.status_code == 200:
                    csrf_match = re.search(
                        r"""<input[^>]+name=['"](?:csrf[-_]?token|_csrf|csrf)['"][^>]+value=['"]([^'"]+)['"]""",
                        get_resp.text,
                        re.IGNORECASE,
                    )
                    if csrf_match:
                        csrf_token = csrf_match.group(1)

                form_data = dict(account.fields)
                if csrf_token:
                    form_data["csrf_token"] = csrf_token

                post_resp = await session_client.post(login_url, data=form_data, headers=account.custom_headers)
                if post_resp.status_code in (200, 201, 204, 302, 303):
                    self.session_clients[account.id] = session_client
                    return True

        except Exception:
            return False

        return False

    def get_client(self, account_id: str) -> Optional[httpx.AsyncClient]:
        """Get authenticated client for account."""
        return self.session_clients.get(account_id)

    async def close_all(self) -> None:
        """Close all HTTP clients."""
        for client in self.session_clients.values():
            await client.aclose()
        if self.client:
            await self.client.aclose()
