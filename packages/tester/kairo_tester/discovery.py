"""Phase 1: Endpoint discovery from route inventory, OpenAPI docs, and bounded crawl (FR-D5, TRD Section 9)."""

import re
from typing import Dict, List, Optional, Set
import httpx
from kairo_analysis.models import RouteInventoryRecord


class EndpointDiscovery:
    """Discovers testable endpoint URLs and maps path parameters from inventory and OpenAPI."""

    def __init__(self, routes: List[RouteInventoryRecord], base_url: str):
        self.routes = routes
        self.base_url = base_url.rstrip("/")
        self.known_identifiers: Set[str] = set()

    def record_identifier(self, identifier: str) -> None:
        """Register a known resource ID discovered from baseline creation or crawl."""
        if identifier and len(identifier) < 100:
            self.known_identifiers.add(identifier)

    def resolve_test_path(self, path_template: str, identifier: Optional[str] = None) -> str:
        """Replace path parameter placeholders (:id, {id}, <id>) with a known or test ID."""
        test_id = identifier or (next(iter(self.known_identifiers)) if self.known_identifiers else "1")
        # Replace Express :id, FastAPI {id}, Flask <id>
        resolved = re.sub(r":([a-zA-Z0-9_]+)", test_id, path_template)
        resolved = re.sub(r"\{[a-zA-Z0-9_]+\}", test_id, resolved)
        resolved = re.sub(r"<[a-zA-Z0-9_:]+>", test_id, resolved)
        return resolved

    async def probe_openapi_spec(self, client: httpx.AsyncClient) -> List[Dict[str, str]]:
        """Probe common OpenAPI specification paths to discover additional endpoints."""
        candidates = ["/openapi.json", "/api/openapi.json", "/docs/json", "/swagger.json"]
        discovered: List[Dict[str, str]] = []

        for p in candidates:
            try:
                resp = await client.get(p)
                if resp.status_code == 200:
                    spec = resp.json()
                    paths = spec.get("paths", {})
                    for path_key, methods in paths.items():
                        for method_name in methods:
                            if method_name.upper() in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
                                discovered.append({"method": method_name.upper(), "path": path_key})
                    break
            except Exception:
                continue

        return discovered
