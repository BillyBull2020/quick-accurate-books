#!/usr/bin/env python3
"""Make every QAB blog image read as bookkeeping, not as generic tech art.

The blog grew in two eras: the older posts carry purple 3D "AI/tech" renders that
have nothing to do with bookkeeping, and the newer ones carry branded cards. This
renders one bookkeeping-specific hero per post — a ledger page with columns of
figures and a rising profit line, the post's own headline, and a lane label
(PAYROLL, CASH FLOW, NONPROFITS, LAW FIRMS, ...) picked from the post's subject.

Each post gets its own file, so no two posts share an image, and every reference —
the post hero, og:image, twitter:image and the blog index card — is rewritten to
point at it.

Run: python scripts/standardize_blog_images.py [--dry-run] [slug ...]
"""
from __future__ import annotations

import io
import math
import os
import random
import re
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

ROOT = "C:/Users/billy/quick-accurate-books"
SITE = "https://quickaccuratebooks.com"
W, H = 1200, 630

CREAM = (250, 249, 245)
INK = (15, 23, 42)
GREEN = (5, 150, 105)
PAPER = (255, 255, 255)

# lane keyword -> (label, accent). First hit wins, so put the specific ones first.
LANES = [
    (("non-profit", "nonprofit", "non profit"), "NONPROFITS", (13, 148, 136)),
    (("law firm", "attorney", "legal"), "LAW FIRMS", (30, 58, 138)),
    (("payroll",), "PAYROLL", (67, 56, 202)),
    (("cash flow", "cash-flow"), "CASH FLOW", (3, 105, 161)),
    (("accounts receivable", "chasing payments"), "ACCOUNTS RECEIVABLE", (180, 83, 9)),
    (("tax", "deduction"), "TAX & DEDUCTIONS", (161, 98, 7)),
    (("audit",), "AUDITS", (127, 29, 29)),
    (("quickbooks", "proadvisor"), "QUICKBOOKS", (21, 128, 61)),
    (("profit and loss", "p&l", "profit-and-loss", "financial foundation"), "PROFIT & LOSS", (5, 122, 85)),
    (("forecast", "budget"), "FORECASTING", (29, 78, 216)),
    (("manufactur",), "MANUFACTURING", (55, 65, 81)),
    (("restaurant", "food"), "RESTAURANTS", (153, 27, 27)),
    (("salon", "spa"), "SALONS & SPAS", (157, 23, 77)),
    (("retail",), "RETAIL", (180, 83, 9)),
    (("construction", "contractor"), "CONTRACTORS", (194, 65, 12)),
    (("auto shop", "auto repair"), "AUTO SHOPS", (153, 27, 27)),
    (("franchise",), "FRANCHISES", (109, 40, 217)),
    (("geо", "geo", "seo", "ai assistant", "answer in"), "GETTING FOUND", (2, 132, 199)),
    (("remote",), "REMOTE BOOKKEEPING", (14, 116, 144)),
    (("receivable", "invoice"), "INVOICING", (180, 83, 9)),
    (("red flag", "mistake", "hidden cost", "diy"), "COSTLY MISTAKES", (185, 28, 28)),
    (("glossary",), "GLOSSARY", (71, 85, 105)),
]
DEFAULT_LANE = ("BOOKKEEPING", (5, 150, 105))


def font(size: int, bold: bool = False):
    for p in ("C:/Windows/Fonts/seguisb.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
              "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def lane_for(title: str, slug: str) -> tuple[str, tuple[int, int, int]]:
    t = f"{title} {slug}".lower()
    for keys, label, col in LANES:
        if any(k in t for k in keys):
            return label, col
    return DEFAULT_LANE


def draw_ledger_panel(img: Image.Image, d: ImageDraw.ImageDraw, accent, seed: int) -> None:
    """A ledger page: ruled columns of figures with a rising profit line over it."""
    panel_x = 742
    d.rectangle([panel_x, 0, W, H], fill=(15, 23, 42))
    for y in range(0, H, 3):  # subtle vertical shade
        if y % 6 == 0:
            d.line([(panel_x, y), (W, y)], fill=(19, 30, 52), width=1)

    # the page, slightly rotated, drawn on its own layer
    pw, ph = 320, 360
    page = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    pd = ImageDraw.Draw(page)
    pd.rectangle([0, 0, pw - 1, ph - 1], fill=PAPER, outline=(203, 213, 225), width=2)
    pd.rectangle([0, 0, pw - 1, 46], fill=accent)             # ledger head
    pd.text((18, 13), "LEDGER", font=font(20, bold=True), fill=(255, 255, 255))
    y = 60
    rnd = random.Random(seed)
    for _ in range(6):                                        # entries
        pd.line([(18, y + 16), (pw - 18, y + 16)], fill=(226, 232, 240), width=1)
        pd.text((18, y), f"{rnd.choice(['01','02','03','04','05','06','07','08','09','10','11','12'])}/"
                         f"{rnd.randint(1, 28):02d}", font=font(15), fill=(100, 116, 139))
        amt = f"${rnd.randint(120, 9800):,}"
        tw = pd.textlength(amt, font=font(17, bold=True))
        pd.text((pw - 18 - tw, y), amt, font=font(17, bold=True), fill=(30, 41, 59))
        y += 38
    pd.line([(18, y + 6), (pw - 18, y + 6)], fill=accent, width=2)

    page = page.rotate(-7, expand=True, resample=Image.Resampling.BICUBIC)
    img.paste(page, (panel_x + 40, 48), page)

    # rising profit line across the bottom of the panel
    pts = []
    for i in range(9):
        x = panel_x + 40 + i * 48
        curve = (i / 8) ** 1.6
        y = H - 130 - int(70 * curve) - (rnd.randint(-8, 8))
        pts.append((x, y))
    d.line(pts, fill=GREEN, width=5, joint="curve")
    for x, y in pts[-1:]:
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=GREEN, outline=(255, 255, 255), width=3)


def render(path: str, headline: str, lane: str, accent) -> None:
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    draw_ledger_panel(img, d, accent, seed=abs(hash(headline)) % 99991)

    d.rectangle([0, 0, 12, H], fill=accent)
    d.text((64, 74), lane, font=font(21, bold=True), fill=accent)

    text = headline.strip()
    size = 34
    for size in (56, 52, 48, 44, 40, 36, 32, 28):
        f = font(size, bold=True)
        wrap_at = max(12, int(600 / (size * 0.52)))
        lines = textwrap.wrap(text, width=wrap_at)
        if len(lines) <= 4:
            break
    y = 128
    for line in lines:
        d.text((62, y), line, font=f, fill=INK)
        y += int(size * 1.22)
    d.rounded_rectangle([62, min(y + 12, H - 150), 176, min(y + 20, H - 142)], radius=4, fill=accent)

    d.rectangle([0, H - 96, W, H], fill=INK)
    d.text((62, H - 72), "Quick Accurate Books", font=font(26, bold=True), fill=(255, 255, 255))
    d.text((62, H - 38), "Bookkeeping · Thornton, Colorado · 303-803-8597", font=font(20),
           fill=(148, 163, 184))
    img.save(path, "PNG", optimize=True)


def safe_slug(slug: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", slug.lower()).strip("-")
    return s[:58]


def main() -> int:
    dry = "--dry-run" in sys.argv
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    blog = io.open(os.path.join(ROOT, "blog.html"), encoding="utf-8", errors="ignore").read()
    slugs = [s for s in dict.fromkeys(re.findall(r'href="/([a-z0-9\-]+)"', blog))
             if os.path.exists(os.path.join(ROOT, s + ".html")) and s not in ("blog", "glossary")]
    if only:
        slugs = [s for s in slugs if s in only]
    print(f"posts to standardise: {len(slugs)}")

    changed = []
    for slug in slugs:
        page = os.path.join(ROOT, slug + ".html")
        s = io.open(page, encoding="utf-8", errors="ignore").read()
        hm = re.search(r"(?is)<h1[^>]*>(.*?)</h1>", s)
        import html as htmlmod
        title = re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", "", hm.group(1)))).strip() if hm else slug
        lane, accent = lane_for(title, slug)
        stem = f"blog_{safe_slug(slug)}"
        rel = f"{stem}.png"
        if not dry:
            render(os.path.join(ROOT, rel), title, lane, accent)
            # point the post page at it
            body = re.sub(r"(?is)<(nav|header|footer).*?</\1>", " ", s)
            old = re.search(r'<img[^>]+src="([^"#?]+\.(?:png|jpg|jpeg|gif|webp))"', body)
            if old and old.group(1) != rel:
                s = s.replace(f'src="{old.group(1)}"', f'src="{rel}"')
            s = re.sub(r"(<meta[^>]+(?:og:image|twitter:image)[^>]+content=')[^']*(')",
                       lambda m: m.group(1) + f"{SITE}/{rel}" + m.group(2), s)
            s = re.sub(r'(<meta[^>]+(?:og:image|twitter:image)[^>]+content=")[^"]*(")',
                       lambda m: m.group(1) + f"{SITE}/{rel}" + m.group(2), s)
            io.open(page, "w", encoding="utf-8", newline="").write(s)
            # point the blog index card at it too — scoped to this post's own <article>
            def _fix_card(m, _slug=slug, _rel=rel):
                block = m.group(0)
                if f'href="/{_slug}"' in block:
                    block = re.sub(r'(<img[^>]+src=")[^"]+(")',
                                   lambda mm: mm.group(1) + _rel + mm.group(2), block, count=1)
                return block
            blog = re.sub(r'<article class="blog-preview">.*?</article>', _fix_card, blog, flags=re.S)
        changed.append((slug, lane, os.path.getsize(os.path.join(ROOT, rel)) // 1024 if not dry else 0))

    if not dry:
        io.open(os.path.join(ROOT, "blog.html"), "w", encoding="utf-8", newline="").write(blog)

    for slug, lane, kb in changed:
        print(f"  {lane:20s} {kb:3d}KB  {slug[:58]}")
    print(f"\n{'would render' if dry else 'rendered'}: {len(changed)} images")
    return 0


if __name__ == "__main__":
    sys.exit(main())
