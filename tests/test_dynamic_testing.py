"""Unit and integration tests for Milestone 3 dynamic testing driver and runner (TRD Section 9)."""

import json
from pathlib import Path
import httpx
import pytest

from kairo_analysis.models import FrameworkType, RouteInventoryRecord, ThreeValuedSignal
from kairo_findings.models import Confidence, Severity, VulnerabilityClass
from kairo_runner.runtime.dev_runtime import DevSandboxRuntime
from kairo_tester import (
    AccountConfig,
    BaselineRecord,
    DynamicTestConfig,
    DynamicTestDriver,
    RateLimiter,
    build_dynamic_evidence,
    cleanup_test_records,
    mask_body_secrets,
    sanitize_headers,
)
from kairo_tester.discovery import EndpointDiscovery
from kairo_tester.sessions import SessionManager
from kairo_tester.tests.cross_account import run_cross_account_test
from kairo_tester.tests.open_routes import run_open_routes_test
from kairo_tester.tests.rate_limit import run_rate_limiting_test
from kairo_tester.tests.role_tampering import run_role_tampering_test


@pytest.mark.asyncio
async def test_rate_limiter_safety_bounds():
    """Verify rate limiter enforces request budget cap (FR-D11)."""
    limiter = RateLimiter(rate=50.0, max_requests=5)
    for _ in range(5):
        acquired = await limiter.acquire()
        assert acquired is True

    # 6th request exceeds budget cap
    assert await limiter.acquire() is False


def test_evidence_sanitization_removes_auth_and_passwords():
    """Verify sensitive headers and body fields are redacted in evidence (FR-D12)."""
    headers = {
        "Authorization": "Bearer super_secret_token_12345",
        "Cookie": "session=abcdef; tracking=123",
        "Content-Type": "application/json",
        "User-Agent": "KAIRO-Runner/1.0",
    }
    sanitized = sanitize_headers(headers)
    assert sanitized["Authorization"] == "<REDACTED>"
    assert sanitized["Cookie"] == "<REDACTED>"
    assert sanitized["Content-Type"] == "application/json"

    body = json.dumps({"username": "alice", "password": "MySuperSecretPassword", "token": "xyz"})
    masked = mask_body_secrets(body)
    assert "MySuperSecretPassword" not in masked
    assert "<MASKED_CREDENTIAL>" in masked
    assert "alice" in masked


def test_endpoint_discovery_resolves_path_parameters():
    """Verify path parameter templates (:id, {id}) are replaced with test identifiers (FR-D5)."""
    discovery = EndpointDiscovery(routes=[], base_url="http://testapp:3000")
    discovery.record_identifier("item_42")

    path1 = discovery.resolve_test_path("/api/invoices/:id/download")
    assert path1 == "/api/invoices/item_42/download"

    path2 = discovery.resolve_test_path("/users/{user_id}/profile", identifier="usr_99")
    assert path2 == "/users/usr_99/profile"


@pytest.mark.asyncio
async def test_cross_account_idor_confirmation():
    """Gate 3 Criteria: Confirm V02 (IDOR / BOLA) with synthetic dual-role sessions (FR-D7)."""
    marker_a = "KAIRO_MARKER_TEST_A_123"

    async def mock_app_handler(request: httpx.Request):
        url = str(request.url)
        if "/api/documents/doc_101" in url and request.method == "GET":
            # Vulnerable: User B gets User A's document data containing marker
            return httpx.Response(
                status_code=200,
                text=f'{{"id": "doc_101", "owner": "user_a", "content": "Sensitive {marker_a}"}}',
            )
        return httpx.Response(status_code=404)

    mock_client = httpx.AsyncClient(base_url="http://testapp", transport=httpx.MockTransport(mock_app_handler))
    rate_limiter = RateLimiter(rate=20.0, max_requests=100)

    record_a = BaselineRecord(
        resource_type="documents",
        record_id="doc_101",
        marker=marker_a,
        read_uri="/api/documents/doc_101",
    )

    findings = await run_cross_account_test(
        records_created_by_a=[record_a],
        client_b=mock_client,
        client_a=mock_client,
        rate_limiter=rate_limiter,
    )

    assert len(findings) == 1
    f = findings[0]
    assert f.vulnerability_class == VulnerabilityClass.V02
    assert f.confidence == Confidence.CONFIRMED  # Upgraded to CONFIRMED dynamically
    assert len(f.evidence) == 1
    assert f.evidence[0].layer == "dynamic"


@pytest.mark.asyncio
async def test_role_tampering_admin_route_confirmation():
    """Gate 3 Criteria: Confirm V03 (Role Tampering / Admin Access) dynamically (FR-D8)."""
    async def mock_admin_app(request: httpx.Request):
        if "/api/admin/users" in str(request.url):
            return httpx.Response(status_code=200, text='[{"id": 1, "role": "admin"}]')
        return httpx.Response(status_code=404)

    mock_client = httpx.AsyncClient(base_url="http://testapp", transport=httpx.MockTransport(mock_admin_app))
    rate_limiter = RateLimiter(rate=20.0, max_requests=100)

    admin_route = RouteInventoryRecord(
        id="express:GET:/api/admin/users",
        method="GET",
        path="/api/admin/users",
        framework=FrameworkType.EXPRESS,
        handler_name="listUsers",
        handler_file="admin.js",
        start_line=10,
        end_line=20,
        authentication=ThreeValuedSignal.DETECTED,
        ownership_check=ThreeValuedSignal.ABSENT,
        role_check=ThreeValuedSignal.ABSENT,
    )

    findings = await run_role_tampering_test(
        routes=[admin_route],
        standard_user_client=mock_client,
        rate_limiter=rate_limiter,
    )

    assert len(findings) == 1
    f = findings[0]
    assert f.vulnerability_class == VulnerabilityClass.V03
    assert f.confidence == Confidence.CONFIRMED
    assert f.severity in (Severity.CRITICAL, Severity.HIGH)


@pytest.mark.asyncio
async def test_open_route_unauthenticated_confirmation():
    """Verify FR-D6 detects unauthenticated write routes and marks CONFIRMED."""
    async def mock_unauth_app(request: httpx.Request):
        if "/api/invoices/delete" in request.url.path and request.method == "POST":
            return httpx.Response(status_code=200, text='{"deleted": true}')
        return httpx.Response(status_code=404)

    mock_client = httpx.AsyncClient(base_url="http://testapp", transport=httpx.MockTransport(mock_unauth_app))
    rate_limiter = RateLimiter(rate=20.0, max_requests=100)

    route = RouteInventoryRecord(
        id="express:POST:/api/invoices/delete",
        method="POST",
        path="/api/invoices/delete",
        framework=FrameworkType.EXPRESS,
        handler_name="deleteInvoice",
        handler_file="invoices.js",
        start_line=50,
        end_line=60,
    )

    findings = await run_open_routes_test(
        routes=[route],
        public_routes=set(),
        anon_client=mock_client,
        rate_limiter=rate_limiter,
    )

    assert len(findings) == 1
    assert findings[0].vulnerability_class == VulnerabilityClass.V01
    assert findings[0].confidence == Confidence.CONFIRMED


@pytest.mark.asyncio
async def test_safety_bounds_cleanup_only_created_records():
    """Verify driver only sends DELETE to records it created (FR-D10)."""
    deleted_urls = []

    async def mock_delete_handler(request: httpx.Request):
        if request.method == "DELETE":
            deleted_urls.append(str(request.url.path))
            return httpx.Response(status_code=204)
        return httpx.Response(status_code=404)

    client = httpx.AsyncClient(base_url="http://testapp", transport=httpx.MockTransport(mock_delete_handler))
    rate_limiter = RateLimiter(rate=20.0, max_requests=10)

    records = [
        BaselineRecord(resource_type="items", record_id="rec_1", marker="m1", read_uri="/api/items/rec_1", delete_uri="/api/items/rec_1"),
        BaselineRecord(resource_type="items", record_id="rec_2", marker="m2", read_uri="/api/items/rec_2", delete_uri="/api/items/rec_2"),
    ]

    count = await cleanup_test_records(records, client, rate_limiter)
    assert count == 2
    assert "/api/items/rec_1" in deleted_urls
    assert "/api/items/rec_2" in deleted_urls


@pytest.mark.asyncio
async def test_full_dynamic_test_driver_orchestration():
    """End-to-end integration test of DynamicTestDriver across all phases."""
    stored_notes = {}

    async def mock_full_app(request: httpx.Request):
        path = request.url.path
        method = request.method

        if path == "/api/auth/login" and method == "POST":
            return httpx.Response(status_code=200, json={"token": "mock_jwt_session"})
        elif path == "/api/notes" and method == "POST":
            import json
            try:
                data = json.loads(request.content)
            except Exception:
                data = {}
            if "authorization" in request.headers:
                stored_notes["note_555"] = data
            return httpx.Response(status_code=201, json={"id": "note_555", **data})
        elif path == "/api/notes/note_555" and method == "GET":
            note = stored_notes.get("note_555", {})
            return httpx.Response(status_code=200, json={"id": "note_555", **note})
        elif path == "/api/admin/config" and method == "GET":
            return httpx.Response(status_code=200, text='{"admin": true}')
        elif path == "/api/notes/note_555" and method == "DELETE":
            return httpx.Response(status_code=204)
        return httpx.Response(status_code=404)

    mock_transport = httpx.MockTransport(mock_full_app)

    config = DynamicTestConfig(
        base_url="http://mockapp:3000",
        accounts=[
            AccountConfig(id="user_a", login_path="/api/auth/login", fields={"user": "a"}),
            AccountConfig(id="user_b", login_path="/api/auth/login", fields={"user": "b"}),
        ],
    )

    routes = [
        RouteInventoryRecord(
            id="express:POST:/api/notes",
            method="POST",
            path="/api/notes",
            framework=FrameworkType.EXPRESS,
            handler_name="createNote",
            handler_file="notes.js",
            start_line=1,
            end_line=10,
        ),
        RouteInventoryRecord(
            id="express:GET:/api/admin/config",
            method="GET",
            path="/api/admin/config",
            framework=FrameworkType.EXPRESS,
            handler_name="adminConfig",
            handler_file="admin.js",
            start_line=1,
            end_line=10,
        ),
    ]

    driver = DynamicTestDriver(config, transport=mock_transport)
    result = await driver.execute(routes=routes)

    assert result.request_count > 0
    # Should confirm IDOR (V02) and Admin Route Access (V03)
    vuln_classes = {f.vulnerability_class for f in result.findings}
    assert VulnerabilityClass.V02 in vuln_classes
    assert VulnerabilityClass.V03 in vuln_classes
    for f in result.findings:
        assert f.confidence == Confidence.CONFIRMED


def test_docker_sandbox_runtime_hardening_flags(tmp_path: Path):
    """Verify DockerSandboxRuntime builds hardened container args and detects runtimes."""
    from kairo_runner.runtime.docker_runtime import DockerSandboxRuntime, detect_runtime_image

    node_dir = tmp_path / "node_app"
    node_dir.mkdir()
    (node_dir / "package.json").write_text('{"name": "demo"}', encoding="utf-8")
    assert detect_runtime_image(node_dir) == "node:20-alpine"

    py_dir = tmp_path / "py_app"
    py_dir.mkdir()
    (py_dir / "requirements.txt").write_text("fastapi\n", encoding="utf-8")
    assert detect_runtime_image(py_dir) == "python:3.12-slim"

    rt = DockerSandboxRuntime(enable_gvisor=True, read_only_rootfs=True)
    args = rt.build_run_args(
        workspace_dir=node_dir,
        image="node:20-alpine",
        start_command="npm start",
        env={"NODE_ENV": "test"},
        container_port=3000,
        host_port=41234,
        container_name="kairo-sandbox-test",
    )

    assert "--cap-drop=ALL" in args
    assert "--security-opt=no-new-privileges:true" in args
    assert "--runtime=runsc" in args
    assert "--read-only" in args
    assert "127.0.0.1:41234:3000" in args
    assert "PORT=3000" in args
    assert "NODE_ENV=test" in args


@pytest.mark.asyncio
async def test_active_security_probes_cors_sqli_and_coverage():
    """Verify active CORS (V10), SQL error leakage (V08), and route coverage tracking."""
    from kairo_tester.tests.security_probes import run_security_probes

    async def mock_app(request: httpx.Request):
        origin = request.headers.get("Origin")
        if origin and "evil.kairo-audit.invalid" in origin:
            return httpx.Response(
                status_code=200,
                headers={
                    "Access-Control-Allow-Origin": origin,
                    "Access-Control-Allow-Credentials": "true",
                },
                text='{"ok": true}',
            )
        if "search" in str(request.url) and ("'" in str(request.url) or "%27" in str(request.url)):
            return httpx.Response(
                status_code=500,
                text="sqlite3.OperationalError: near \"'\": syntax error",
            )
        return httpx.Response(status_code=200, text="ok")

    client = httpx.AsyncClient(base_url="http://testapp", transport=httpx.MockTransport(mock_app))
    limiter = RateLimiter(rate=50.0, max_requests=100)
    routes = [
        RouteInventoryRecord(
            id="express:GET:/api/search",
            method="GET",
            path="/api/search",
            framework=FrameworkType.EXPRESS,
            handler_name="search",
            handler_file="search.js",
            start_line=1,
            end_line=10,
        )
    ]

    findings, probed = await run_security_probes(routes=routes, client=client, rate_limiter=limiter)
    await client.aclose()

    assert probed == 1
    classes = {f.vulnerability_class for f in findings}
    assert VulnerabilityClass.V10 in classes
    assert VulnerabilityClass.V08 in classes


def test_cross_layer_route_normalized_merge():
    """Verify static and dynamic findings on the same route+class merge and upgrade to CONFIRMED."""
    from kairo_findings.merge import merge_layer_findings
    from kairo_findings.models import CodeLocation, Evidence, FindingBase

    static_f = FindingBase(
        vulnerability_class=VulnerabilityClass.V01,
        title="Missing Auth (Static)",
        severity=Severity.HIGH,
        confidence=Confidence.POSSIBLE,
        plain_language_explanation="Static check",
        remediation_advice="Add auth",
        fingerprint="static_fp_1",
        location=CodeLocation(file_path="routes.js", start_line=10, end_line=15),
        route_path="/api/notes",
        route_method="POST",
        evidence=[Evidence(layer="static", description="AST found no auth")],
    )
    dynamic_f = FindingBase(
        vulnerability_class=VulnerabilityClass.V01,
        title="Missing Auth (Dynamic)",
        severity=Severity.HIGH,
        confidence=Confidence.CONFIRMED,
        plain_language_explanation="Dynamic check",
        remediation_advice="Add auth",
        fingerprint="dynamic_fp_1",
        route_path="/api/notes/",
        route_method="post",
        evidence=[Evidence(layer="dynamic", description="201 Created without auth", request_method="POST")],
    )

    merged = merge_layer_findings([static_f, dynamic_f])
    assert len(merged) == 1
    assert merged[0].confidence == Confidence.CONFIRMED
    assert merged[0].location is not None
    assert len(merged[0].evidence) == 2
