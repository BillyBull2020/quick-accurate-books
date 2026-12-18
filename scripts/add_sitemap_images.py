#!/usr/bin/env python3
"""Add <image:image> entries to sitemap.xml (Google image sitemap extension).

For every <url> in sitemap.xml whose page (slug.html) exists, pull its og:image (or the
first blog_*.png in the page) and emit an <image:image> with the image URL and the page
title. Idempotent — re-running replaces the image blocks rather than duplicating them.

    python scripts/add_sitemap_images.py
"""
from __future__ import annotations

import io
import os
import re

QAB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(QAB)
SITE = "https://quickaccuratebooks.com/"
SITEMAP = "sitemap.xml"


def main() -> int:
    xml = io.open(SITEMAP, encoding="utf-8").read()

    # ensure the image namespace is declared
    if "xmlns:image=" not in xml:
        xml = xml.replace(
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">', 1)

    # strip any previous <image:image> blocks so this is idempotent
    xml = re.sub(r"\s*<image:image>.*?</image:image>", "", xml, flags=re.S)

    def add_img(m):
        block = m.group(0)
        lm = re.search(r"<loc>([^<]+)</loc>", block)
        if not lm:
            return block
        loc = lm.group(1).strip()
        slug = loc[len(SITE):].strip("/") if loc.startswith(SITE) else ""
        if not slug or slug == "":
            slug = "index"
        path = slug + ".html"
        if not os.path.exists(path):
            return block
        page = io.open(path, encoding="utf-8", errors="ignore").read()
        img = None
        m2 = re.search(r"<meta[^>]*property=['\"]og:image['\"][^>]*content=['\"]([^'\"]+)['\"]", page, re.S)
        if m2:
            img = m2.group(1).strip()
        if not img:
            m3 = re.search(r"<img[^>]+src=['\"]([^'\"]*blog_[^'\"]+\.(?:png|jpg|jpeg))['\"]", page)
            if m3:
                img = SITE + m3.group(1)
        if not img or not img.startswith("http"):
            return block
        t = re.search(r"<title>(.*?)</title>", page, re.S)
        title = re.sub(r"\s*\|\s*Quick Accurate Books\s*$", "", t.group(1)).strip() if t else slug
        title = (title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
        imgx = (img.replace("&", "&amp;"))
        entry = (f"\n    <image:image>\n      <image:loc>{imgx}</image:loc>\n"
                 f"      <image:title>{title}</image:title>\n    </image:image>")
        return block.replace("</url>", entry + "\n  </url>", 1)

    xml = re.sub(r"<url>.*?</url>", add_img, xml, flags=re.S)
    io.open(SITEMAP, "w", encoding="utf-8", newline="\n").write(xml)
    n = xml.count("<image:image>")
    print(f"sitemap: {xml.count('<url>')} urls, {n} image entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
