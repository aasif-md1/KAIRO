"""Rate limiting token bucket and budget cap for test safety bounds (FR-D11, TRD Section 9)."""

import asyncio
import time


class RateLimiter:
    """Token bucket rate limiter enforcing requests/second cap and overall request budget."""

    def __init__(self, rate: float = 20.0, max_requests: int = 2000):
        self.rate = rate  # requests per second
        self.max_requests = max_requests
        self.capacity = rate
        self.tokens = rate
        self.last_update = time.monotonic()
        self.requests_sent = 0

    async def acquire(self) -> bool:
        """Wait until a token is available. Returns False if total budget exceeded."""
        if self.requests_sent >= self.max_requests:
            return False

        while True:
            now = time.monotonic()
            elapsed = now - self.last_update
            self.last_update = now

            # Replenish tokens based on elapsed time
            self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)

            if self.tokens >= 1.0:
                self.tokens -= 1.0
                self.requests_sent += 1
                return True

            # Calculate sleep duration to next token
            sleep_time = (1.0 - self.tokens) / self.rate
            await asyncio.sleep(max(0.01, sleep_time))
