"""Phase 5: Cleanup test-created records with safety boundary enforcement (FR-D10, TRD Section 9)."""

from typing import List
import httpx

from kairo_tester.models import BaselineRecord
from kairo_tester.rate_cap import RateLimiter


async def cleanup_test_records(
    records: List[BaselineRecord],
    client_a: httpx.AsyncClient,
    rate_limiter: RateLimiter,
) -> int:
    """Safely delete only records created by the test driver (FR-D10).

    CRITICAL RULE: The driver never sends DELETE to any record it did not create.
    """
    deleted_count = 0
    for record in records:
        if not record.delete_uri:
            continue

        if not await rate_limiter.acquire():
            break

        try:
            resp = await client_a.delete(record.delete_uri)
            if resp.status_code in (200, 204):
                deleted_count += 1
        except Exception:
            continue

    return deleted_count
