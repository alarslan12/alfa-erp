"""Change-aware cover filename indexing for Banner Studio's local cover folders.

Only directory metadata is inspected on repeated Excel imports. New/removed
filenames (including subfolders) invalidate the index. Image replacement at
the same path needs no reindex: renderers still open the current file bytes.
"""
from __future__ import annotations

import os
from pathlib import Path
import threading


class CoverIndexCache:
    def __init__(self):
        self._lock = threading.RLock()
        self._cache = {}

    @staticmethod
    def _signature(folder):
        root = Path(folder)
        if not root.is_dir():
            return ()
        stamp = []
        for parent, children, _files in os.walk(root):
            children.sort()
            path = Path(parent)
            try:
                metadata = path.stat()
                stamp.append((str(path), metadata.st_mtime_ns, metadata.st_ino))
            except OSError:
                return None
        return tuple(stamp)

    def index(self, folder, scanner):
        folder = str(Path(folder))
        stamp = self._signature(folder)
        with self._lock:
            old = self._cache.get(folder)
            if stamp is not None and old and old[0] == stamp:
                return old[1]
            result = scanner(folder)
            # Never cache an index for a directory whose metadata changed
            # while it was being scanned.
            after = self._signature(folder)
            if stamp is not None and after == stamp:
                self._cache[folder] = (after, result)
            else:
                self._cache.pop(folder, None)
            return result

    def invalidate(self, folder=None):
        with self._lock:
            if folder is None:
                self._cache.clear()
            else:
                self._cache.pop(str(Path(folder)), None)
