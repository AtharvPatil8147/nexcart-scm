"""Small process-local request cooldowns for authenticated actions."""

import threading
import time
from collections import deque
from math import ceil


class UserRequestLimiter:
    """Apply per-key cooldown and rolling-window limits without blocking workers."""

    def __init__(self) -> None:
        self._requests: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def retry_after(
        self,
        key: str,
        *,
        cooldown_seconds: int,
        limit: int,
        window_seconds: int,
    ) -> int | None:
        with self._lock:
            now = time.monotonic()
            cutoff = now - window_seconds
            requests = self._requests.setdefault(key, deque())
            while requests and requests[0] <= cutoff:
                requests.popleft()

            if requests and now - requests[-1] < cooldown_seconds:
                return max(1, ceil(cooldown_seconds - (now - requests[-1])))
            if len(requests) >= limit:
                return max(1, ceil(requests[0] + window_seconds - now))

            requests.append(now)
            if len(self._requests) > 2048:
                expired = [
                    request_key
                    for request_key, values in self._requests.items()
                    if not values or values[-1] <= cutoff
                ]
                for request_key in expired:
                    self._requests.pop(request_key, None)
            return None


user_request_limiter = UserRequestLimiter()
