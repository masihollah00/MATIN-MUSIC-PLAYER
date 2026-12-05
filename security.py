import time
from collections import defaultdict, deque

class RateLimiter:
    """Small in-process anti-flood guard. State resets when the process restarts."""
    def __init__(self, limit: int = 6, window: int = 10, burst: int = 2):
        self.limit = limit
        self.window = window
        self.burst = burst
        self.events = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        q = self.events[key]
        while q and now - q[0] > self.window:
            q.popleft()
        if len(q) >= self.limit:
            return False
        if len(q) >= self.burst and now - q[-1] < 0.8:
            return False
        q.append(now)
        return True
