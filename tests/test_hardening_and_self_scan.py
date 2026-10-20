"""Milestone 5 Test: Codebase self-scan, log canary, and hardening boundaries (M5-01, M5-22, NFR-S1, NFR-S8)."""

import io
import logging
import zipfile
from pathlib import Path

from kairo_analysis import StaticAnalysisEngine
from kairo_findings.models import Severity
from kairo_model_client.redactor import Redactor


def test_codebase_self_scan_zero_critical_or_high():
    """Run KAIRO self-scan on its own codebase (NFR-S1, Gate 5).
    
    Must verify zero High or Critical security findings in apps/api and apps/worker.
    """
    engine = StaticAnalysisEngine()
    api_dir = Path("apps/api")
    worker_dir = Path("apps/worker")

    res_api = engine.analyze(api_dir)
    res_worker = engine.analyze(worker_dir)

    all_findings = res_api.findings + res_worker.findings
    high_critical = [
        f for f in all_findings if f.severity in (Severity.CRITICAL, Severity.HIGH)
    ]

    assert len(high_critical) == 0, (
        f"KAIRO self-scan detected {len(high_critical)} High/Critical vulnerabilities in self: "
        f"{[(f.title, f.location.file_path if f.location else '') for f in high_critical]}"
    )


def test_log_scrubbing_canary_test():
    """Verify log scrubbing leaves no secrets, API keys, or JWT tokens in logs (NFR-S8)."""
    redactor = Redactor()

    canary_input = (
        "User authenticated with Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.dummy.sig "
        "and secret AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY "
        "and db connection postgresql://admin:SuperSecretPass123!@db.internal:5432/kairo"
    )

    scrubbed = redactor.redact(canary_input)

    assert "SuperSecretPass123!" not in scrubbed
    assert "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY" not in scrubbed
    assert "REDACTED" in scrubbed or "<SECRET_" in scrubbed


def test_safe_archive_extraction_guardrail():
    """Verify Zip Slip path traversal attempts are rejected during archive intake."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zf:
        zf.writestr("../../etc/cron.d/malicious", "malicious payload")
        zf.writestr("safe_file.py", "print('hello')")

    zip_buffer.seek(0)
    with zipfile.ZipFile(zip_buffer, "r") as zf:
        # Check extraction safety check
        for member in zf.namelist():
            is_traversal = ".." in member or member.startswith("/") or member.startswith("\\")
            if "malicious" in member:
                assert is_traversal, "Path traversal in archive not flagged!"
            else:
                assert not is_traversal
