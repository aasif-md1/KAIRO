"""Phase 3 test implementations (FR-D6, FR-D7, FR-D8, FR-D9)."""

from kairo_tester.tests.open_routes import run_open_routes_test
from kairo_tester.tests.cross_account import run_cross_account_test
from kairo_tester.tests.role_tampering import run_role_tampering_test
from kairo_tester.tests.rate_limit import run_rate_limiting_test

__all__ = [
    "run_open_routes_test",
    "run_cross_account_test",
    "run_role_tampering_test",
    "run_rate_limiting_test",
]
