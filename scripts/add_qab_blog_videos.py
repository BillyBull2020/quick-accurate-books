#!/usr/bin/env python3
"""Wire the generated hero clips (video/<slug>.mp4) into Quick Accurate Books blog posts.

For every blog post that has video/<slug>.mp4:
  * the hero <img> is replaced by a muted looping <video poster="the same png">
    (the same class / inline style is kept so each of the three post templates renders it)
  * .post-image img CSS is extended to .post-image video where that template is used
  * a VideoObject JSON-LD block is added once, before </head>
  * the blog index card gets a "▶ Video" badge (the poster image stays the card image)

Idempotent: posts already carrying the video src are left alone.
Run: python scripts/add_qab_blog_videos.py [--dry]
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(r"C:/Users/billy/quick-accurate-books")
SITE = "https://quickaccuratebooks.com"
VIDDIR = ROOT / "video"
UPLOAD_DATE = "2026-12-17"

BADGE = '<span class="video-badge">&#9654; Video</span>'


def blog_slugs(blog_html: str) -> list[str]:
    return [s for s in dict.fromkeys(re.findall(r'href="/([a-z0-9\-]+)"', blog_html))
            if (ROOT / (s + ".html")).exists() and s not in ("blog", "glossary")]


def video_object(slug: str, title: str, desc: str, poster: str) -> str:
    obj = {
        "@context": "https://schema.org",
        "@type": "VideoObject",
        "name": title,
        "description": (desc or title)[:290],
        "thumbnailUrl": f"{SITE}/{poster}",
        "uploadDate": UPLOAD_DATE,
        "duration": "PT2.7S",
        "contentUrl": f"{SITE}/video/{slug}.mp4",
        "url": f"{SITE}/{slug}",
    }
    return ('    <script type="application/ld+json">\n    '
            + json.dumps(obj, ensure_ascii=False, indent=2).replace("\n", "\n    ")
            + '\n    </script>\n')


def main() -> int:
    dry = "--dry" in sys.argv
    blog_path = ROOT / "blog.html"
    blog = io.open(blog_path, encoding="utf-8", errors="ignore").read()
    slugs = blog_slugs(blog)

    have_video = []
    for slug in slugs:
        if (VIDDIR / (slug + ".mp4")).exists():
            have_video.append(slug)
    print(f"blog posts: {len(slugs)}  with video: {len(have_video)}")

    changed = 0
    for slug in have_video:
        page = ROOT / (slug + ".html")
        s = io.open(page, encoding="utf-8", errors="ignore").read()
        if f'video/{slug}.mp4' in s:
            continue
        # locate the hero img (first blog_*.png img in the file)
        m = re.search(r'<img\b[^>]*\bsrc=["\'](blog_[^"\']+\.png)["\'][^>]*>', s)
        if not m:
            print("  no hero img:", slug)
            continue
        tag = m.group(0)
        poster = m.group(1)

        def attr(name: str) -> str:
            mm = re.search(r'\b' + name + r'=["\']([^"\']*)["\']', tag)
            return mm.group(1) if mm else ""

        cls = attr("class")
        style = attr("style")
        alt = attr("alt")

        attrs = [f'src="video/{slug}.mp4"', f'poster="{poster}"', 'autoplay', 'loop', 'muted',
                 'playsinline', 'preload="metadata"', 'width="1280"', 'height="704"']
        if cls:
            attrs.append(f'class="{cls}"')
        if style:
            attrs.append(f'style="{style}"')
        if alt:
            attrs.append(f'aria-label="{alt.replace(chr(34), "&quot;")}"')
        vtag = "<video " + " ".join(attrs) + "></video>"
        s = s[: m.start()] + vtag + s[m.end():]

        # template A: .post-image img { ... } rule
        s = s.replace(".post-image img {", ".post-image img, .post-image video {", 1)

        # VideoObject JSON-LD (once)
        if '"VideoObject"' not in s:
            tm = re.search(r"<meta[^>]+property=['\"]og:title['\"][^>]+content=['\"]([^'\"]*)['\"]", s)
            dm = re.search(r"<meta[^>]+name=['\"]description['\"][^>]+content=['\"]([^'\"]*)['\"]", s)
            title = tm.group(1) if tm else slug
            desc = dm.group(1) if dm else ""
            block = video_object(slug, title, desc, poster)
            s = s.replace("</head>", block + "</head>", 1)

        if not dry:
            io.open(page, "w", encoding="utf-8", newline="").write(s)
        changed += 1
        print("  video hero:", slug)

    # blog index: a "🎬 Video" chip in the meta row (an overlay badge covered the
    # card artwork's own lane label and headline, so it lives in the meta line)
    META_VIDEO = '<span style="color: var(--primary-green);">&#127916; Video</span>'

    def add_badge(m):
        block = m.group(0)
        sm = re.search(r'href="/([a-z0-9\-]+)"', block)
        if not sm:
            return block
        slug = sm.group(1)
        if slug not in have_video:
            return block
        if META_VIDEO not in block:
            block = re.sub(r'(<div class="blog-preview-meta">.*?)(</div>)',
                           lambda mm: mm.group(1) + "\n                        " + META_VIDEO + "\n                    " + mm.group(2),
                           block, count=1, flags=re.S)
        # the card image becomes the same muted looping clip the BioDynamX cards use,
        # with the branded png kept as the poster
        im = re.search(r'<div class="blog-preview-image">\s*<img\b[^>]*\bsrc="([^"]+\.png)"[^>]*>', block)
        if im and f'video/{slug}.mp4' not in block:
            tag = im.group(0)
            am = re.search(r'\balt="([^"]*)"', tag)
            alt = (am.group(1) if am else "").replace('"', "&quot;")
            vtag = (f'<div class="blog-preview-image">\n                    '
                    f'<video src="video/{slug}.mp4" poster="{im.group(1)}" autoplay loop muted '
                    f'playsinline preload="metadata" width="1280" height="704"'
                    + (f' aria-label="{alt}"' if alt else "")
                    + '></video>')
            block = block[:im.start()] + vtag + block[im.end():]
        return block

    blog = re.sub(r'<article class="blog-preview">.*?</article>', add_badge, blog, flags=re.S)

    if not dry:
        io.open(blog_path, "w", encoding="utf-8", newline="").write(blog)

    badges = blog.count(META_VIDEO)
    print(f"pages changed: {changed}; index video chips: {badges}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
