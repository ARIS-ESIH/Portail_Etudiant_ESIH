from __future__ import annotations

import time
from collections import defaultdict, deque


class InMemoryRateLimiter:
    """Limiteur de débit en mémoire (remplaçable par Redis en production).

    Protège la connexion et la réinitialisation de mot de passe contre le brute force
    par adresse IP et par compte (Section 4.1).
    """

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, max_attempts: int, window_seconds: int) -> tuple[bool, int]:
        """Retourne (autorisé, retry_after_secondes)."""
        now = time.monotonic()
        cutoff = now - window_seconds
        bucket = self._hits[key]

        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        if len(bucket) >= max_attempts:
            retry_after = max(1, int(bucket[0] + window_seconds - now))
            return False, retry_after

        bucket.append(now)
        return True, 0

    def reset(self, key: str | None = None) -> None:
        if key is None:
            self._hits.clear()
        else:
            self._hits.pop(key, None)


rate_limiter = InMemoryRateLimiter()

