#!/usr/bin/env python3
"""Submit Quick Accurate Books URLs to IndexNow (Bing, Yandex, Seznam).

IndexNow is the only push channel into Bing, which is what most LLM/copilot
answer layers read. Run after every deploy:  python3 scripts/indexnow_submit.py --all

Mirrors the BioDynamX script, with the QAB host and key. Exit code is always 0
so a search-engine hiccup can never fail a deploy.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "quickaccuratebooks.com"
KEY = "f8e7d6c5b4a39281706f5e4d3c2b1a09"
ENDPOINTS = [
    "https://api.indexnow.org/indexnow",
    "https://www.bing.com/indexnow",
    "https://yandex.com/indexnow",
    "https://search.seznam.cz/indexnow",
]
LOG = os.path.join(ROOT, "logs", "indexnow-submitted.json")


def sitemap_urls() -> list[str]:
    path = os.path.join(ROOT, "sitemap.xml")
    if not os.path.exists(path):
        return []
    text = open(path, encoding="utf-8", errors="ignore").read()
    urls = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text)
    # never submit the .html forms; the live canonical is cleanUrls
    return sorted({u.replace(".html", "") for u in urls})


def submit(urls: list[str]) -> dict:
    if not urls:
        return {}
    payload = json.dumps({
        "host": HOST,
        "key": KEY,
        "keyLocation": f"https://{HOST}/{KEY}.txt",
        "urlList": urls,
    }).encode()
    status = {}
    for ep in ENDPOINTS:
        req = urllib.request.Request(
            ep, data=payload,
            headers={"Content-Type": "application/json; charset=utf-8",
                     "User-Agent": "QAB-SEO/1.0"},
        )
        name = ep.split("//")[1].split("/")[0]
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                status[name] = r.status
        except urllib.error.HTTPError as e:
            status[name] = f"HTTP {e.code}"
        except Exception as e:
            status[name] = f"{type(e).__name__}: {e}"
    return status


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("urls", nargs="*")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()

    urls = args.urls if args.urls else sitemap_urls()
    if not urls:
        print("nothing to submit")
        return 0

    print(f"IndexNow: {len(urls)} url(s) to {HOST}")
    status = submit(urls)
    for k, v in status.items():
        print(f"  {k:<26} {v}")

    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    hist = []
    if os.path.exists(LOG):
        try:
            existing = json.load(open(LOG, encoding="utf-8"))
            hist = existing if isinstance(existing, list) else [existing]
        except Exception:
            hist = []
    hist.append({
        "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "count": len(urls),
        "urls": urls[:200],
        "endpoints": status,
    })
    json.dump(hist, open(LOG, "w", encoding="utf-8"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
