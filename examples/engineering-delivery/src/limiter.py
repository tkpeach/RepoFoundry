import time
from typing import Dict, Tuple


class TokenBucketLimiter:
    """基于令牌桶算法的轻量级限流器。"""

    def __init__(self, capacity: int, refill_rate_per_sec: float):
        if capacity <= 0:
            raise ValueError("Capacity must be positive")
        if refill_rate_per_sec <= 0:
            raise ValueError("Refill rate must be positive")
        self.capacity = float(capacity)
        self.refill_rate = float(refill_rate_per_sec)
        # key -> (current_tokens, last_refill_timestamp)
        self._buckets: Dict[str, Tuple[float, float]] = {}

    def _refill(self, tokens: float, last_time: float, now: float) -> Tuple[float, float]:
        delta = max(0.0, now - last_time)
        new_tokens = min(self.capacity, tokens + delta * self.refill_rate)
        return new_tokens, now

    def allow(self, key: str = "default", cost: int = 1, current_time: float = None) -> bool:
        if cost <= 0:
            raise ValueError("Cost must be positive integer")
        now = time.monotonic() if current_time is None else current_time
        tokens, last_time = self._buckets.get(key, (self.capacity, now))
        tokens, last_time = self._refill(tokens, last_time, now)

        if tokens >= cost:
            self._buckets[key] = (tokens - cost, last_time)
            return True
        else:
            self._buckets[key] = (tokens, last_time)
            return False
