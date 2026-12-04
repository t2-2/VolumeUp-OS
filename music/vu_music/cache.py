"""Local caches. TtlCache: small JSON metadata. ArtCache: album-art files with size-capped LRU pruning.
NOTE: Sidra's own library/playlist data is cached by Chromium inside Sidra (see --disk-cache-size in player.conf);
the OS cannot and does not intercept it."""
import hashlib
import json
import os
import time
import urllib.request
from pathlib import Path


class TtlCache:
    def __init__(self, path, ttl_seconds, clock=time.time):
        self.path, self.ttl, self.clock = Path(path), ttl_seconds, clock
        try:
            self.data = json.loads(self.path.read_text())
        except (OSError, ValueError):
            self.data = {}

    def get(self, key):
        e = self.data.get(key)
        if not e or self.clock() - e["t"] > self.ttl:
            return None
        return e["v"]

    def set(self, key, value):
        self.data[key] = {"t": self.clock(), "v": value}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data))
        os.replace(tmp, self.path)

    def purge_expired(self):
        now = self.clock()
        self.data = {k: v for k, v in self.data.items() if now - v["t"] <= self.ttl}


def _http_fetch(url, timeout=8):
    if not url.startswith(("http://", "https://")):
        raise ValueError("unsupported art URL scheme")
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.read(8 * 2**20)


class ArtCache:
    def __init__(self, directory, max_bytes=64 * 2**20, fetch=_http_fetch):
        self.dir, self.max_bytes, self.fetch = Path(directory), max_bytes, fetch
        self.dir.mkdir(parents=True, exist_ok=True)

    def _path(self, url):
        return self.dir / hashlib.sha256(url.encode()).hexdigest()

    def get(self, url):
        if url.startswith("file://"):
            p = Path(url[7:])
            return p if p.is_file() else None
        p = self._path(url)
        if p.is_file():
            os.utime(p)
            return p
        try:
            data = self.fetch(url)
        except Exception:
            return None
        p.write_bytes(data)
        self.prune()
        return p

    def prune(self):
        files = sorted((f for f in self.dir.iterdir() if f.is_file()), key=lambda f: f.stat().st_mtime)
        total = sum(f.stat().st_size for f in files)
        while files and total > self.max_bytes:
            f = files.pop(0)
            total -= f.stat().st_size
            f.unlink()
