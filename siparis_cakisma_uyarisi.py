"""In-memory notification window for newly rejected cloud operations.

The durable outbox and review archive remain the source of truth. The banner
is only a short-lived presentation of a new rejection.
"""
import hashlib
import json
import time


def _key(entry):
    raw = json.dumps(entry, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(raw.encode('utf-8')).digest()


class ConflictNotice:
    SECONDS = 14

    def __init__(self, archived=(), clock=time.monotonic):
        # Historical entries loaded at startup are already known.
        self._seen = {_key(entry) for entry in archived}
        self._active = set()
        self._until = 0.0
        self._clock = clock

    def observe(self, entries):
        current = {_key(entry) for entry in entries}
        new = current - self._seen
        self._seen.update(current)
        if self._clock() >= self._until:
            self._active.clear()
        self._active.intersection_update(current)
        if new:
            self._active.update(new)
            self._until = self._clock() + self.SECONDS
        remaining = max(0.0, self._until - self._clock())
        if not remaining:
            self._active.clear()
        active = [entry for entry in entries if _key(entry) in self._active]
        return bool(new), active, remaining if active else 0.0
