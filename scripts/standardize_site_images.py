#!/usr/bin/env python3
"""Make every QAB page carry a matching bookkeeping image.

The blog is consistent now; the rest of the site is not. The six money pages
(services, pricing, payroll, contractors, nonprofits, QuickBooks cleanup) ship
with no image at all, and seven posts that live in the sitemap but never made it
into the blog index still point at the old purple tech renders.

This walks sitemap.xml, and for each content page:
  * if it has a content image, replaces it with a card of its own;
  * if it has none, inserts one right after the hero header / <h1>;
each card carrying the page's own headline and a lane label from its subject.

Skips: /, /blog, /privacy, /terms, /glossary (index has its own photography).

Run: python scripts/standardize_site_images.py [--dry-run] [slug ...]
"""
from __future__ import annotations

import html as hm
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from standardize_blog_images import (  # noqa: E402
    ROOT, SITE, lane_for, render, safe_slug,
)

SKIP = {"", "blog", "privacy", "terms", "glossary"}

IMG_BLOCK = (
    '\n        <figure class="page-image" style="margin: 0 0 44px;">\n'
    '            <img src="{rel}" alt="{alt}" width="1200" height="630" loading="lazy" '
    'decoding="async" style="width:100%; height:auto; display:block; border-radius:20px; '
    'box-shadow:0 24px 60px rgba(15,23,42,0.12);">\n'
    '        </figure>'
)


def main() -> int:
    dry = "--dry-run" in sys.argv
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    sm = io.open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8", errors="ignore").read()
    slugs = [u.replace(SITE, "").strip("/") for u in re.findall(r"<loc>([^<]+)</loc>", sm)]
    slugs = [s for s in dict.fromkeys(slugs) if s not in SKIP and os.path.exists(os.path.join(ROOT, s + ".html"))]
    if only:
        slugs = [s for s in slugs if s in only]
    print(f"pages to standardise: {len(slugs)}")

    replaced = inserted = 0
    for slug in slugs:
        page = os.path.join(ROOT, slug + ".html")
        s = io.open(page, encoding="utf-8", errors="ignore").read()
        hm_ = re.search(r"(?is)<h1[^>]*>(.*?)</h1>", s)
        title = re.sub(r"\s+", " ", hm.unescape(re.sub(r"<[^>]+>", "", hm_.group(1)))).strip() if hm_ else slug
        lane, accent = lane_for(title, slug)
        rel = f"blog_{safe_slug(slug)}.png"

        if dry:
            has = bool(re.search(r'<img[^>]+src="[^"]+\.(?:png|jpg|jpeg|gif|webp)"', s))
            print(f"  {'replace' if has else 'insert '} {lane:20s} {slug[:52]}")
            continue

        render(os.path.join(ROOT, rel), title, lane, accent)

        # 1. an existing content image gets swapped for this page's card
        body = re.sub(r"(?is)<(nav|footer).*?</\1>", " ", s)
        old = re.search(r'<img[^>]+src="([^"#?]+\.(?:png|jpg|jpeg|gif|webp))"', body)
        if old and "logo" not in old.group(1).lower() and "tanya" not in old.group(1).lower():
            if old.group(1) != rel:
                s = s.replace(f'src="{old.group(1)}"', f'src="{rel}"')
                replaced += 1
        else:
            # 2. no image: drop one in after the hero header, else after the <h1>
            block = IMG_BLOCK.format(rel=rel, alt=hm.escape(title, quote=True))
            # inside <main> first: .svc-body caps the column at 860px, so a figure
            # parked outside it would stretch full-bleed and break the rhythm.
            for pat in (r"(?is)(<main[^>]*>)", r"(?is)(</header>)"):
                m = re.search(pat, s)
                if m:
                    at = m.end()
                    s = s[:at] + block + s[at:]
                    inserted += 1
                    break

        # social cards
        s = re.sub(r"(<meta[^>]+(?:og:image|twitter:image)[^>]+content=')[^']*(')",
                   lambda m: m.group(1) + f"{SITE}/{rel}" + m.group(2), s)
        s = re.sub(r'(<meta[^>]+(?:og:image|twitter:image)[^>]+content=")[^"]*(")',
                   lambda m: m.group(1) + f"{SITE}/{rel}" + m.group(2), s)
        if "og:image" not in s:
            s = s.replace("</head>",
                          f'    <meta property="og:image" content="{SITE}/{rel}">\n</head>', 1)
        io.open(page, "w", encoding="utf-8", newline="").write(s)
        print(f"  {lane:20s} {slug[:56]}")

    print(f"\nreplaced: {replaced} | newly inserted: {inserted}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
