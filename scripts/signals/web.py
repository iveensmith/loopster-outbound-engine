#!/usr/bin/env python3
"""Small shared web helpers for the free signal scripts (raw HTML only, no JavaScript rendering)."""
import re, urllib.request, urllib.error

def fetch(url, timeout=15):
    """-> (status, final_url, html). status 0 means the page could not be read."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (gtm-signals)", "Accept": "text/html"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.geturl(), r.read(2_000_000).decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, url, ""
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return 0, url, ""

def text_of(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", " ", html)))

def snippet(text, m, width=110):
    a, b = max(0, m.start() - width), min(len(text), m.end() + width)
    return text[a:b].strip()
