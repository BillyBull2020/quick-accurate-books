#!/usr/bin/env python3
"""Give every QAB blog post a topical hero image.

10 blog posts shipped with no image at all — no hero, no og:image, nothing for a
social card or an answer engine to lift.

Two-stage source, because the free generative endpoint is unreliable:
  1. try Pollinations (flux) up to 3 times with backoff for a real photograph of
     the subject;
  2. if it keeps failing, render a branded editorial card locally with PIL —
     palette from the site, the post's own headline and vertical, so the image
     still matches the post and never blocks on a network.

Then insert the image in the same .post-image markup the newer posts already use,
and wire og:image / twitter:image.

Run: python scripts/add_blog_images.py [--force] [--cards-only] [slug ...]
"""
from __future__ import annotations

import html as hm
import os
import re
import sys
import textwrap
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://quickaccuratebooks.com"
W, H = 1200, 630

GREEN = (5, 150, 105)
DARK = (2, 6, 23)
CREAM = (250, 249, 245)

STYLE = ("editorial documentary photograph, warm natural window light, shallow depth of field, "
         "muted forest-green and cream palette, uncluttered, no text, no logos, no watermarks")

# slug -> (prompt, alt, file stem, eyebrow, accent colour)
POSTS = {
    "why-farmers-businesses-in-thornton-co-need-a-bookkeeper-not-just-a-cpa": (
        "a farmer's weathered hands and a paper ledger with receipts on a wooden farmhouse table beside a window",
        "A farmer reconciling a paper ledger with receipts on a farmhouse table",
        "blog_farmers-bookkeeper", "FARM & RANCH", (180, 120, 40)),
    "ive-reconciled-1000+-months-of-farmers-books-heres-what-every-owner-gets-wrong": (
        "an old farm ledger book open on a kitchen table with a coffee mug, grain receipts and a calculator",
        "An open farm ledger book with a calculator and coffee on a kitchen table",
        "blog_farmers-reconciled", "FARM & RANCH", (180, 120, 40)),
    "ive-reconciled-1000+-months-of-startups-books-heres-what-every-owner-gets-wrong": (
        "a startup founder's desk with a laptop showing a cash flow chart, a notebook of expenses and coffee",
        "A startup founder's desk with a laptop showing a cash flow chart",
        "blog_startups-reconciled", "STARTUPS", (79, 70, 229)),
    "ive-reconciled-1000-months-of-law-firms-books-heres-what-every-owner-gets-wrong": (
        "a quiet law office desk with a leather chair, client files, a trust account ledger and a fountain pen",
        "A law office desk with client files, a trust account ledger and a fountain pen",
        "blog_lawfirms-reconciled", "LAW FIRMS", (30, 58, 138)),
    "the-13-week-cash-flow-forecast-that-could-save-your-trucking-companies-business": (
        "a trucking company owner reviewing a thirteen week cash flow chart on paper in a dispatch office",
        "A trucking company owner reviewing a thirteen week cash flow forecast",
        "blog_trucking-cashflow", "TRUCKING", (51, 65, 85)),
    "the-construction-companies-tax-deductions-your-cpa-is-missing-because-they-dont-": (
        "a construction site office desk with a hard hat, subcontractor invoices and receipts",
        "A construction office desk with a hard hat, subcontractor invoices and receipts",
        "blog_construction-deductions", "CONSTRUCTION", (194, 65, 12)),
    "the-law-firms-bookkeeping-checklist-7-things-youre-probably-doing-wrong": (
        "a printed bookkeeping checklist on a law office desk beside trust account statements and a pen",
        "A bookkeeping checklist on a law office desk beside trust account statements",
        "blog_lawfirms-checklist", "LAW FIRMS", (30, 58, 138)),
    "why-auto-shops-businesses-in-thornton-co-need-a-bookkeeper-not-just-a-cpa": (
        "an auto repair shop service counter with repair orders, parts invoices and a laptop",
        "An auto repair shop counter with repair orders, parts invoices and a laptop",
        "blog_autoshops-bookkeeper", "AUTO SHOPS", (153, 27, 27)),
    "why-franchises-owners-who-do-their-own-books-are-losing-14000-per-year": (
        "a small franchise owner at a back office desk at night doing bookkeeping by hand, receipts stacked beside a laptop",
        "A franchise owner doing bookkeeping by hand at night with receipts stacked beside a laptop",
        "blog_franchises-owndbooks", "FRANCHISES", (109, 40, 217)),
    "why-non-profits-businesses-dont-fail-from-low-revenue-—-they-fail-from-cash-flow": (
        "a nonprofit director's desk with grant paperwork and a cash flow chart",
        "A nonprofit director's desk with grant paperwork and a cash flow chart",
        "blog_nonprofits-cashflow", "NONPROFITS", (13, 148, 136)),
    # 2026-12-11 auto-blog post. Its "image" was a flat teal rectangle with the
    # words Quick Accurate Books on it — 94% single colour — which is why the
    # post looked imageless. Overwriting the same filename fixes the post page,
    # the og:image and the blog index card in one move.
    "bookkeeping-in-thornton-co-what-local-franchises-owners-should-expect": (
        "a franchise owner reviewing franchise royalty and payroll paperwork at a back office desk",
        "A franchise owner reviewing royalty and payroll paperwork at a back office desk",
        "blog_bookkeeping-in-thornton-co-what-local-fr", "FRANCHISES · THORNTON", (109, 40, 217)),
}

HEADLINES = {}  # filled from the HTML at runtime


def find_font(size: int, bold: bool = False):
    """Return a TrueType font when one exists, else PIL's bitmap default."""
    candidates = [
        "C:/Windows/Fonts/seguisb.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/georgiab.ttf" if bold else "C:/Windows/Fonts/georgia.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def render_card(path: str, headline: str, eyebrow: str, accent: tuple[int, int, int]) -> None:
    """A branded editorial card: cream ground, accent panel, full headline.

    Deterministic and watermark-free, which the free generative endpoint is not
    (its output carried a pollinations.ai stamp and letterbox bars).
    """
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)

    # right-hand accent panel
    panel_x = 760
    tint = tuple(int(c + (255 - c) * 0.88) for c in accent)
    d.rectangle([panel_x, 0, W, H], fill=tint)
    d.rectangle([panel_x, 0, panel_x + 6, H], fill=accent)

    # ledger rules inside the panel
    line_col = tuple(int(c + (255 - c) * 0.55) for c in accent)
    for i in range(1, 9):
        y = i * 68
        d.line([(panel_x + 40, y), (W - 30, y)], fill=line_col, width=2)
    for i in range(1, 4):
        x = panel_x + 40 + i * 130
        d.line([(x, 20), (x, H - 120)], fill=line_col, width=2)
    # a small bar-chart motif, rising
    bars = [0.35, 0.5, 0.62, 0.8, 0.95]
    base = H - 150
    for i, hgt in enumerate(bars):
        bx = panel_x + 60 + i * 62
        bh = int((H - 260) * hgt * 0.55)
        d.rounded_rectangle([bx, base - bh, bx + 38, base], radius=6, fill=accent)

    # left accent rail
    d.rectangle([0, 0, 12, H], fill=accent)

    # eyebrow
    f_eye = find_font(21, bold=True)
    d.text((72, 74), eyebrow, font=f_eye, fill=accent)

    # headline, auto-fitted so nothing is ever cut off
    text = headline.strip()
    for size in (58, 54, 50, 46, 42, 38, 34, 30):
        f_head = find_font(size, bold=True)
        wrap_at = max(14, int(660 / (size * 0.52)))
        lines = textwrap.wrap(text, width=wrap_at)
        if len(lines) <= 4:
            break
    y = 132
    lh = int(size * 1.22)
    for line in lines:
        d.text((70, y), line, font=f_head, fill=DARK)
        y += lh

    # accent rule under the headline
    d.rounded_rectangle([70, min(y + 14, H - 150), 190, min(y + 22, H - 142)], radius=4, fill=accent)

    # footer
    d.rectangle([0, H - 104, W, H], fill=DARK)
    d.text((72, H - 78), "Quick Accurate Books", font=find_font(28, bold=True), fill=(255, 255, 255))
    d.text((72, H - 42), "Bookkeeping · Thornton, Colorado · 303-803-8597",
           font=find_font(22), fill=(148, 163, 184))
    img.save(path, "PNG", optimize=True)


def fetch_photo(prompt: str, out_path: str, seed: int) -> bool:
    q = urllib.parse.quote(f"{prompt}, {STYLE}")
    url = (f"https://image.pollinations.ai/prompt/{q}"
           f"?width=1200&height=630&nologo=true&model=flux&seed={seed}")
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "QAB-SEO/1.0"})
            with urllib.request.urlopen(req, timeout=150) as r:
                data = r.read()
            if len(data) > 9000 and data[:2] == b"\xff\xd8":
                with open(out_path, "wb") as fh:
                    fh.write(data)
                return True
        except Exception as e:
            print(f"    pollinations attempt {attempt+1}: {type(e).__name__} {str(e)[:60]}")
        time.sleep(12)
    return False


def insert_markup(s: str, stem: str, alt: str) -> str:
    if '<div class="post-image"' in s:
        return s
    block = (
        '\n    <div class="post-image" style="margin: 0 0 50px; border-radius: 24px; overflow: hidden;'
        ' box-shadow: 0 30px 80px rgba(0,0,0,0.12);">\n'
        f'        <img src="{stem}.png" alt="{hm.escape(alt, quote=True)}" '
        'width="1200" height="630" loading="eager" decoding="async" '
        'style="width: 100%; height: auto; display: block;">\n'
        '    </div>\n'
    )
    for pat in (r"(?is)</header>", r"(?is)</h1>"):
        m = re.search(pat, s)
        if m:
            return s[: m.end()] + block + s[m.end():]
    return s


def wire_social(s: str, stem: str) -> str:
    if "og:image" in s:
        return s
    url = f"{SITE}/{stem}.png"
    return s.replace(
        "</head>",
        f"    <meta property='og:image' content='{url}'>\n"
        f"    <meta property='og:image:width' content='1200'>\n"
        f"    <meta property='og:image:height' content='630'>\n"
        f"    <meta name='twitter:image' content='{url}'>\n</head>",
        1,
    )


def headline_of(s: str) -> str:
    m = re.search(r"(?is)<h1[^>]*>(.*?)</h1>", s)
    if not m:
        return ""
    t = re.sub(r"(?s)<[^>]+>", "", m.group(1))
    return re.sub(r"\s+", " ", hm.unescape(t)).strip()


def main() -> int:
    slugs = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    cards_only = "--cards-only" in sys.argv
    photos = "--photos" in sys.argv          # opt-in: the free endpoint watermarks
    targets = slugs or list(POSTS)
    done = 0
    for i, slug in enumerate(targets):
        prompt, alt, stem, eyebrow, accent = POSTS[slug]
        page = os.path.join(ROOT, f"{slug}.html")
        if not os.path.exists(page):
            print(f"skip (no such post): {slug}")
            continue
        s = open(page, encoding="utf-8", errors="ignore").read()
        if '<div class="post-image"' in s and not force:
            print(f"skip (already has an image): {slug}")
            continue
        img_path = os.path.join(ROOT, f"{stem}.png")
        source = "existing"
        if force or not os.path.exists(img_path):
            source = "card"
            if photos and not cards_only:
                print(f"  {slug}: trying photograph ...")
                if fetch_photo(prompt, img_path, seed=2000 + i * 7):
                    source = "photo"
                    print("    got a photograph")
            if source == "card":
                render_card(img_path, headline_of(s) or slug.replace("-", " "), eyebrow, accent)
                print("    rendered branded card")
        new = wire_social(insert_markup(s, stem, alt), stem)
        if new == s:
            print(f"  !! no insertion point in {slug}")
            continue
        open(page, "w", encoding="utf-8", newline="").write(new)
        done += 1
        print(f"  ok [{source}] {stem}.png {os.path.getsize(img_path)//1024}KB")
    print(f"\nposts given an image: {done}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
