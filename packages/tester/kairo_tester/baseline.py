"""Phase 2: Baseline record creation by Account A using unique scan markers (FR-D7, TRD Section 9)."""

import secrets
from typing import List, Optional
import httpx

from kairo_analysis.models import RouteInventoryRecord
from kairo_tester.models import BaselineRecord
from kairo_tester.rate_cap import RateLimiter


class BaselineManager:
    """Creates baseline records as Account A carrying unique markers to test cross-account isolation."""

    def __init__(self, rate_limiter: RateLimiter, scan_marker: Optional[str] = None):
        self.rate_limiter = rate_limiter
        self.scan_marker = scan_marker or f"KAIRO_MARKER_{secrets.token_hex(6)}"
        self.created_records: List[BaselineRecord] = []

    async def create_baseline_for_route(
        self,
        route: RouteInventoryRecord,
        client: httpx.AsyncClient,
    ) -> Optional[BaselineRecord]:
        """Attempt to create a marked test record using a discovered POST creation route."""
        if route.method.upper() != "POST":
            return None

        # Exclude auth or login endpoints from baseline data creation
        if any(ign in route.path.lower() for ign in ["login", "signin", "register", "signup", "auth", "logout"]):
            return None

        if not await self.rate_limiter.acquire():
            return None

        # Payload carrying the unique scan marker
        payload = {
            "title": f"Test Document {self.scan_marker}",
            "name": f"Item {self.scan_marker}",
            "description": f"KAIRO Security Audit Record {self.scan_marker}",
            "content": f"Audit Baseline Content {self.scan_marker}",
        }

        try:
            resp = await client.post(route.path, json=payload)
            if resp.status_code in (200, 201):
                record_id = None
                try:
                    data = resp.json()
                    if isinstance(data, dict):
                        record_id = str(data.get("id") or data.get("_id") or data.get("uuid") or "")
                except Exception:
                    pass

                if not record_id:
                    record_id = secrets.token_hex(4)

                read_uri = f"{route.path}/{record_id}".replace("//", "/")
                delete_uri = read_uri

                record = BaselineRecord(
                    resource_type=route.path.strip("/").split("/")[-1],
                    record_id=record_id,
                    marker=self.scan_marker,
                    read_uri=read_uri,
                    update_uri=read_uri,
                    delete_uri=delete_uri,
                    created_payload=payload,
                )
                self.created_records.append(record)
                return record
        except Exception:
            return None

        return None
