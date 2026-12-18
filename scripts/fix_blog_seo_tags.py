#!/usr/bin/env python3
"""Repair the SEO tags on quickaccuratebooks.com pages.

Fixes found by the 2026-12-18 audit:
  * og:image:width / og:image:height carried the image URL instead of 1200 / 630 (52 pages)
  * 2 blog posts shipped no og:image (twitter:image existed)
  * 1 post had no twitter:card
  * 6 posts: BlogPosting JSON-LD had no "image"
  * datePublished / dateModified in JSON-LD were "December 18, 2026" instead of ISO "2026-12-18"
  * 2 posts carried "local seo/geo" keyword stuffing in the BlogPosting keywords

Idempotent. Run:  python scripts/fix_blog_seo_tags.py [--dry]
"""
from __future__ import annotations

import argparse
import glob
import io
import json
import os
import re
import sys
from datetime import datetime

QAB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(QAB)
SITE = "https://quickaccuratebooks.com/"

MONTHS = {m: i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August",
     "September", "October", "November", "December"], 1)}


def to_iso(s: str) -> str:
    s = (s or "").strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return s
    m = re.fullmatch(r"([A-Za-z]+)\.?\s+(\d{1,2}),?\s+(\d{4})", s)
    if m and m.group(1) in MONTHS:
        return f"{m.group(3)}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}"
    return s


def walk(obj, fn):
    if isinstance(obj, list):
        return [walk(x, fn) for x in obj]
    if isinstance(obj, dict):
        obj = {k: walk(v, fn) for k, v in obj.items()}
        return fn(obj)
    return obj


def repair_page(path: str, dry: bool) -> list[str]:
    slug = os.path.basename(path)[:-5]
    h = io.open(path, encoding="utf-8", errors="ignore").read()
    orig = h
    notes = []

    # ---- A. og:image:width / height must be numbers (match the real image) ---
    ogm = re.search(r"property=['\"]og:image['\"][^>]*content=['\"]([^'\"]+)['\"]", h) or \
        re.search(r"content=['\"]([^'\"]+)['\"][^>]*property=['\"]og:image['\"]", h)
    dims = {"og:image:width": "1200", "og:image:height": "630"}
    if ogm:
        f = os.path.basename(ogm.group(1).split("?")[0])
        if os.path.exists(f):
            try:
                from PIL import Image
                w, ht = Image.open(f).size
                dims = {"og:image:width": str(w), "og:image:height": str(ht)}
            except Exception:
                pass
    for prop, good in dims.items():
        pat = re.compile(r"(<meta[^>]*property=['\"]" + prop + r"['\"][^>]*content=['\"])([^'\"]*)(['\"])")

        def repl(m):
            if re.fullmatch(r"\d+", m.group(2).strip()):
                return m.group(0)
            notes.append(f"{prop}: {m.group(2)[:50]} -> {good}")
            return m.group(1) + good + m.group(3)

        h = pat.sub(repl, h)
        # also handle attribute order content first
        pat2 = re.compile(r"(<meta[^>]*content=['\"])([^'\"]*)(['\"][^>]*property=['\"]" + prop + r"['\"])")
        h = pat2.sub(lambda m: m.group(0) if re.fullmatch(r"\d+", m.group(2).strip()) else m.group(1) + good + m.group(3), h)

    # ---- B. og:image / twitter:image / twitter:card -------------------------
    ti = re.search(r"<meta[^>]*name=['\"]twitter:image['\"][^>]*content=['\"]([^'\"]+)['\"]", h)
    og = re.search(r"<meta[^>]*property=['\"]og:image['\"][^>]*content=['\"]([^'\"]+)['\"]", h)
    img_url = (og.group(1) if og else (ti.group(1) if ti else None))
    if img_url and not og:
        # insert right after the canonical link (or before </head>)
        m = re.search(r"^.*<link[^>]*rel=['\"]canonical['\"][^>]*>\s*$", h, flags=re.M)
        add = (f"\n    <meta property='og:image' content='{img_url}'>"
               f"\n    <meta property='og:image:width' content='1200'>"
               f"\n    <meta property='og:image:height' content='630'>")
        if m:
            h = h[:m.end()] + add + h[m.end():]
        elif "</head>" in h:
            h = h.replace("</head>", add + "\n</head>", 1)
        notes.append("added og:image " + img_url[-60:])
    elif og and not ti:
        h = h.replace("</head>", f"    <meta name='twitter:image' content='{og.group(1)}'>\n</head>", 1)
        notes.append("added twitter:image")
    if og and not re.search(r"name=['\"]twitter:card['\"]", h):
        h = h.replace("</head>", "    <meta name='twitter:card' content='summary_large_image'>\n</head>", 1)
        notes.append("added twitter:card")

    # ---- C. JSON-LD fixes ---------------------------------------------------
    def fix_block(block: str) -> str:
        raw = block
        try:
            obj = json.loads(raw)
        except Exception:
            # fall back to text-level date normalisation only
            def dsub(m):
                iso = to_iso(m.group(2))
                return m.group(1) + iso + m.group(3)
            return re.sub(r'("date(?:Published|Modified)"\s*:\s*")([^"]+)(")', dsub, raw)

        def fn(node):
            if not isinstance(node, dict):
                return node
            ty = node.get("@type")
            is_bp = ty == "BlogPosting" or (isinstance(ty, list) and "BlogPosting" in ty)
            if is_bp:
                for k in ("datePublished", "dateModified"):
                    if k in node and isinstance(node[k], str):
                        iso = to_iso(node[k])
                        if iso != node[k]:
                            node[k] = iso
                            notes.append(f"{k} -> {iso}")
                if img_url and not node.get("image"):
                    node["image"] = {"@type": "ImageObject", "url": img_url}
                    notes.append("BlogPosting.image added")
                kw = node.get("keywords")
                if isinstance(kw, str) and "seo/geo" in kw.lower():
                    title = node.get("headline") or slug.replace("-", " ")
                    node["keywords"] = f"{title}, quick accurate books, bookkeeping, Colorado small business accounting"
                    notes.append("keywords cleaned")
            return node

        new = walk(obj, fn)
        if new != obj:
            return "\n" + json.dumps(new, indent=2, ensure_ascii=False) + "\n    "
        return raw

    def block_sub(m):
        return m.group(1) + fix_block(m.group(2)) + m.group(3)

    h = re.sub(r'(<script[^>]*application/ld\+json[^>]*>)(.*?)(</script>)', block_sub, h, flags=re.S)

    if h != orig and not dry:
        io.open(path, "w", encoding="utf-8", newline="\n").write(h)
    return notes


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()
    changed = 0
    only_law = 0
    for p in sorted(glob.glob("*.html")):
        if p == "thornton-law-firm-profit-audit.html":
            continue  # rebuilt separately (corrupted head)
        n = repair_page(p, args.dry)
        if n:
            changed += 1
            print(f"{p}: {len(n)} fixes")
            for x in n[:4]:
                print("   -", x[:110])
    print(f"\npages changed: {changed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
