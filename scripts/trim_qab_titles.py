#!/usr/bin/env python3
"""Trim overly long <title> tags on QAB pages to SERP length (~60 chars).

Heuristic: drop the brand suffix, prefer cutting at a colon / dash / sentence end when the
lead is long enough to stand alone, otherwise cut at a word boundary.
Usage: python trim_qab_titles.py [--apply]
"""
import glob, html, io, os, re, sys

QAB = r"C:/Users/billy/quick-accurate-books/"
APPLY = "--apply" in sys.argv
MAX = 60

SUFFIX = re.compile(r"\s*\|\s*(Quick Accurate Books|Bookkeeping Insights)\s*$")


def shorten(t: str) -> str:
    raw = html.unescape(t).strip()
    s = SUFFIX.sub("", raw).strip()
    s = re.sub(r"\s+", " ", s)

    if len(s) <= MAX:
        return s if s != raw.rstrip() else t

    # sentence end
    for sep in (". ", "? ", "! "):
        i = s.find(sep)
        if i >= 30:
            cand = s[: i + 1].strip()
            if len(cand) <= MAX:
                return cand
    # colon
    if ":" in s:
        cand = s.split(":", 1)[0].strip()
        if 26 <= len(cand) <= MAX:
            return cand
    # dash
    for sep in (" — ", " – ", " - "):
        if sep in s:
            cand = s.split(sep, 1)[0].strip()
            if 26 <= len(cand) <= MAX:
                return cand
    # parentheses
    if " (" in s:
        cand = s.split(" (", 1)[0].strip()
        if 26 <= len(cand) <= MAX:
            return cand
    # word boundary
    words = s.split()
    out = []
    for w in words:
        if len(" ".join(out + [w])) > MAX:
            break
        out.append(w)
    if len(out) >= 3:
        return " ".join(out).rstrip(" ,;:-—–")
    return s[:MAX].rstrip()


def main():
    rows = []
    for f in sorted(glob.glob(QAB + "*.html")):
        h = io.open(f, encoding="utf-8", errors="ignore").read()
        m = re.search(r"<title>(.*?)</title>", h, re.S)
        if not m:
            continue
        old = m.group(1)
        plain = html.unescape(old).strip()
        if len(plain) <= 70:
            continue
        new_plain = shorten(old)
        rows.append((os.path.basename(f), plain, new_plain))
    for f, o, n in rows:
        print(f"{len(o):3d}->{len(n):2d} {f[:48]:50s}\n      OLD: {o}\n      NEW: {n}")
    print(f"\n{len(rows)} titles to trim")
    if APPLY:
        for f, o, n in rows:
            p = QAB + f
            h = io.open(p, encoding="utf-8", errors="ignore").read()
            h2 = re.sub(r"<title>.*?</title>", "<title>" + html.escape(n, quote=False) + "</title>", h, count=1, flags=re.S)
            # keep og:title / twitter:title in step when they matched the old title
            for k in ("og:title", "twitter:title"):
                pat = re.compile(r'(<meta[^>]*' + ("property" if k.startswith("og") else "name") +
                                 r'=["\']' + k + r'["\'][^>]*content=["\'])([^"\']*)(["\'])')
                h2 = pat.sub(lambda mm: mm.group(1) + html.escape(n, quote=False) + mm.group(3), h2)
            if h2 != h:
                io.open(p, "w", encoding="utf-8", newline="\n").write(h2)
        print("applied")


if __name__ == "__main__":
    main()
