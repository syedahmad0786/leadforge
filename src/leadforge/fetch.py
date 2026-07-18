"""Fetch a page's HTML. Two sources, one interface.

- fixture: read a local HTML file (used by the demo + verification, so we
  never hammer real sites during tests — planted ground truth doctrine).
- live: stealth HTTP via curl_cffi (browser TLS fingerprint) if installed;
  falls back to urllib. Respects robots by default at the discovery layer.

Live fetching hits real websites — the caller's responsibility to do so
politely and within each site's terms. The engine defaults to fixture mode.
"""

from __future__ import annotations

from pathlib import Path


def fetch_fixture(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8", errors="ignore")


def fetch_live(url: str, timeout: float = 15.0) -> str:
    """Stealth fetch. curl_cffi impersonates a real browser's TLS fingerprint
    to avoid trivial bot blocks; urllib is the keyless fallback."""
    try:
        from curl_cffi import requests as creq
        r = creq.get(url, impersonate="chrome", timeout=timeout)
        return r.text
    except ImportError:
        import urllib.request
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (compatible; leadforge/0.1)"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="ignore")
