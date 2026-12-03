import sys
from pathlib import Path
import unittest

# Ensure src is importable
SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from limiter import TokenBucketLimiter


class TestTokenBucketLimiter(unittest.TestCase):
    def test_initial_burst(self):
        limiter = TokenBucketLimiter(capacity=3, refill_rate_per_sec=1.0)
        self.assertTrue(limiter.allow("user1", cost=1, current_time=100.0))
        self.assertTrue(limiter.allow("user1", cost=2, current_time=100.0))
        # Now empty
        self.assertFalse(limiter.allow("user1", cost=1, current_time=100.0))

    def test_refill_over_time(self):
        limiter = TokenBucketLimiter(capacity=2, refill_rate_per_sec=1.0)
        self.assertTrue(limiter.allow("k", cost=2, current_time=10.0))
        self.assertFalse(limiter.allow("k", cost=1, current_time=10.5))
        # After 1.0 second, 1 token is refilled
        self.assertTrue(limiter.allow("k", cost=1, current_time=11.0))

    def test_invalid_parameters(self):
        with self.assertRaises(ValueError):
            TokenBucketLimiter(capacity=0, refill_rate_per_sec=1.0)
        limiter = TokenBucketLimiter(capacity=5, refill_rate_per_sec=1.0)
        with self.assertRaises(ValueError):
            limiter.allow("k", cost=0)


if __name__ == "__main__":
    unittest.main()
