#!/usr/bin/env python3
"""Make every QAB blog image read as bookkeeping, not as generic tech art.

Each post gets its own branded card: the post's own headline and lane label
(PAYROLL, CASH FLOW, NONPROFITS, LAW FIRMS, ...) on a cream panel, plus one of
ten bookkeeping illustrations on the navy panel — a ledger page, a profit bar
chart, an invoice with a PAID stamp, a payroll summary, a due-date calendar, a
calculator, a budget donut, a receipt, a month-end close checklist, or a
business card. The illustration is picked deterministically from the slug so
regenerating gives the same picture and the blog no longer looks like one
tile repeated forty times.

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
import zlib

from PIL import Image, ImageDraw, ImageFont

try:
    import qab_card_v2 as _card_v2
except Exception:  # pragma: no cover
    _card_v2 = None

ROOT = "C:/Users/billy/quick-accurate-books"
SITE = "https://quickaccuratebooks.com"
W, H = 1200, 630
PX = 742  # left edge of the navy illustration panel

CREAM = (250, 249, 245)
INK = (15, 23, 42)
NAVY = (15, 23, 42)
NAVY_2 = (30, 41, 59)
GREEN = (5, 150, 105)
PAPER = (255, 255, 255)
SLATE = (100, 116, 139)
MUTED = (148, 163, 184)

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


def _lighten(col, f: float):
    return tuple(int(c + (255 - c) * f) for c in col)


def _panel_bg(d: ImageDraw.ImageDraw) -> None:
    d.rectangle([PX, 0, W, H], fill=NAVY)
    for y in range(0, H, 6):
        d.line([(PX, y), (W, y)], fill=(19, 30, 52), width=1)


def _paper(img: Image.Image, w: int, h: int, rot: float, pos: tuple[int, int],
           outline=(203, 213, 225)):
    page = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pd = ImageDraw.Draw(page)
    pd.rectangle([0, 0, w - 1, h - 1], fill=PAPER, outline=outline, width=2)
    if rot:
        page = page.rotate(rot, expand=True, resample=Image.Resampling.BICUBIC)
    img.paste(page, pos, page)
    return pd


# --------------------------------------------------------------------------- 1 ledger
def draw_ledger_panel(img, d, accent, rnd) -> None:
    """A ledger page: ruled columns of figures with a rising profit line."""
    _panel_bg(d)
    pw, ph = 320, 360
    page = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    pd = ImageDraw.Draw(page)
    pd.rectangle([0, 0, pw - 1, ph - 1], fill=PAPER, outline=(203, 213, 225), width=2)
    pd.rectangle([0, 0, pw - 1, 46], fill=accent)
    pd.text((18, 13), "LEDGER", font=font(20, bold=True), fill=(255, 255, 255))
    y = 60
    for _ in range(6):
        pd.line([(18, y + 16), (pw - 18, y + 16)], fill=(226, 232, 240), width=1)
        pd.text((18, y), f"{rnd.choice(['01','02','03','04','05','06','07','08','09','10','11','12'])}/"
                         f"{rnd.randint(1, 28):02d}", font=font(15), fill=SLATE)
        amt = f"${rnd.randint(120, 9800):,}"
        tw = pd.textlength(amt, font=font(17, bold=True))
        pd.text((pw - 18 - tw, y), amt, font=font(17, bold=True), fill=NAVY_2)
        y += 38
    pd.line([(18, y + 6), (pw - 18, y + 6)], fill=accent, width=2)
    page = page.rotate(-7, expand=True, resample=Image.Resampling.BICUBIC)
    img.paste(page, (PX + 40, 48), page)

    pts = []
    for i in range(9):
        x = PX + 40 + i * 48
        curve = (i / 8) ** 1.6
        y = H - 130 - int(70 * curve) - (rnd.randint(-8, 8))
        pts.append((x, y))
    d.line(pts, fill=GREEN, width=5, joint="curve")
    for x, y in pts[-1:]:
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=GREEN, outline=(255, 255, 255), width=3)


# --------------------------------------------------------------------------- 2 bar chart
def draw_bar_panel(img, d, accent, rnd) -> None:
    _panel_bg(d)
    d.text((PX + 44, 44), "PROFIT BY MONTH", font=font(20, bold=True), fill=accent)
    base_y = 500
    n, bw, gap = 6, 44, 20
    x = PX + 52
    for i in range(n):
        h = 70 + i * 42 + rnd.randint(-10, 10)
        col = GREEN if i == n - 1 else accent
        d.rounded_rectangle([x, base_y - h, x + bw, base_y], radius=9, fill=col)
        val = f"{(h * 45):,}"
        tw = d.textlength(val, font=font(16, bold=True))
        d.text((x + bw / 2 - tw / 2, base_y - h - 28), val, font=font(16, bold=True), fill=(226, 232, 240))
        x += bw + gap
    d.line([(PX + 36, base_y), (W - 36, base_y)], fill=SLATE, width=2)
    d.text((PX + 52, base_y + 16), "JAN   FEB   MAR   APR   MAY   JUN", font=font(16), fill=SLATE)


# --------------------------------------------------------------------------- 3 invoice
def draw_invoice_panel(img, d, accent, rnd) -> None:
    _panel_bg(d)
    pw, ph = 330, 400
    page = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    pd = ImageDraw.Draw(page)
    pd.rectangle([0, 0, pw - 1, ph - 1], fill=PAPER, outline=(203, 213, 225), width=2)
    pd.rectangle([0, 0, pw - 1, 52], fill=accent)
    pd.text((18, 15), "INVOICE  #1042", font=font(20, bold=True), fill=(255, 255, 255))
    rows = [("Bookkeeping", rnd.randint(600, 1400)), ("Payroll", rnd.randint(300, 900)),
            ("Cleanup", rnd.randint(400, 1200))]
    y = 76
    total = 0
    for name, amt in rows:
        pd.text((18, y), name, font=font(18), fill=NAVY_2)
        a = f"${amt:,}"
        tw = pd.textlength(a, font=font(18, bold=True))
        pd.text((pw - 18 - tw, y), a, font=font(18, bold=True), fill=NAVY_2)
        pd.line([(18, y + 26), (pw - 18, y + 26)], fill=(226, 232, 240), width=1)
        y += 44
        total += amt
    pd.line([(18, y + 4), (pw - 18, y + 4)], fill=accent, width=2)
    pd.text((18, y + 16), "TOTAL", font=font(20, bold=True), fill=NAVY)
    t = f"${total:,}"
    tw = pd.textlength(t, font=font(24, bold=True))
    pd.text((pw - 18 - tw, y + 12), t, font=font(24, bold=True), fill=accent)
    # PAID stamp
    stamp = Image.new("RGBA", (150, 64), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stamp)
    sd.rounded_rectangle([2, 2, 146, 60], radius=10, outline=GREEN, width=5)
    sd.text((24, 12), "PAID", font=font(34, bold=True), fill=GREEN)
    stamp = stamp.rotate(12, expand=True, resample=Image.Resampling.BICUBIC)
    page.alpha_composite(stamp, (150, ph - 120))
    page = page.rotate(-5, expand=True, resample=Image.Resampling.BICUBIC)
    img.paste(page, (PX + 40, 44), page)


# --------------------------------------------------------------------------- 4 payroll
def draw_payroll_panel(img, d, accent, rnd) -> None:
    _panel_bg(d)
    pw, ph = 320, 380
    page = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    pd = ImageDraw.Draw(page)
    pd.rectangle([0, 0, pw - 1, ph - 1], fill=PAPER, outline=(203, 213, 225), width=2)
    pd.rectangle([0, 0, pw - 1, 50], fill=accent)
    pd.text((18, 14), "PAYROLL RUN", font=font(20, bold=True), fill=(255, 255, 255))
    gross = rnd.randint(3800, 6200)
    tax = int(gross * 0.22)
    net = gross - tax
    rows = [("Gross pay", f"${gross:,}"), ("Taxes held", f"-${tax:,}"), ("Net pay", f"${net:,}")]
    y = 78
    for i, (name, amt) in enumerate(rows):
        bold = i == 2
        pd.text((18, y), name, font=font(19, bold=bold), fill=NAVY if bold else NAVY_2)
        tw = pd.textlength(amt, font=font(19, bold=True))
        col = accent if bold else NAVY_2
        pd.text((pw - 18 - tw, y), amt, font=font(19, bold=True), fill=col)
        pd.line([(18, y + 30), (pw - 18, y + 30)], fill=(226, 232, 240), width=1)
        y += 52
    # little pay-check bars
    y += 8
    for i in range(4):
        w = int((pw - 36) * (0.45 + 0.15 * i))
        pd.rounded_rectangle([18, y, 18 + w, y + 10], radius=5, fill=_lighten(accent, 0.55))
        y += 22
    page = page.rotate(4, expand=True, resample=Image.Resampling.BICUBIC)
    img.paste(page, (PX + 44, 48), page)
    d.ellipse([W - 96, H - 176, W - 40, H - 120], fill=GREEN)
    d.line([(W - 82, H - 148), (W - 72, H - 138), (W - 54, H - 158)], fill=(255, 255, 255), width=5,
           joint="curve")


# --------------------------------------------------------------------------- 5 calendar
def draw_calendar_panel(img, d, accent, rnd) -> None:
    _panel_bg(d)
    pw, ph = 340, 380
    page = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    pd = ImageDraw.Draw(page)
    pd.rectangle([0, 0, pw - 1, ph - 1], fill=PAPER, outline=(203, 213, 225), width=2)
    pd.rectangle([0, 0, pw - 1, 50], fill=accent)
    pd.text((18, 14), "DUE DATES", font=font(20, bold=True), fill=(255, 255, 255))
    cols = 7
    cw = (pw - 30) / cols
    start_y = 78
    for r in range(5):
        for c in range(cols):
            day = r * 7 + c + 1
            if day > 31:
                continue
            cx = 16 + c * cw
            cy = start_y + r * 56
            col = NAVY_2 if c < 5 else (203, 213, 225)
            pd.text((cx + 12, cy), str(day), font=font(17), fill=col)
    # circle a deadline
    dr, dc = 2, 4  # day 19
    cx = 16 + dc * cw + 12
    cy = start_y + dr * 56 - 4
    pd.ellipse([cx - 14, cy - 14, cx + 38, cy + 38], outline=accent, width=4)
    page = page.rotate(-4, expand=True, resample=Image.Resampling.BICUBIC)
    img.paste(page, (PX + 42, 48), page)
    d.text((PX + 60, H - 92), "CLOSE BY THE 10TH", font=font(20, bold=True), fill=GREEN)


# --------------------------------------------------------------------------- 6 calculator
def draw_calculator_panel(img, d, accent, rnd) -> None:
    _panel_bg(d)
    x0, y0, x1, y1 = PX + 110, 70, W - 110, H - 96
    d.rounded_rectangle([x0, y0, x1, y1], radius=34, fill=accent)
    # screen
    d.rounded_rectangle([x0 + 26, y0 + 26, x1 - 26, y0 + 118], radius=14, fill=(5, 10, 25))
    val = f"{rnd.randint(10, 90) * 1000 + rnd.randint(100, 999):,}"
    tw = d.textlength(val, font=font(42, bold=True))
    d.text((x1 - 42 - tw, y0 + 46), val, font=font(42, bold=True), fill=(226, 232, 240))
    # buttons 4x4
    bx0, by0 = x0 + 26, y0 + 146
    bw = (x1 - x0 - 52 - 3 * 16) / 4
    bh = 58
    labels = ["7", "8", "9", "÷", "4", "5", "6", "×", "1", "2", "3", "-", "0", ".", "=", "+"]
    for i, lab in enumerate(labels):
        r, c = divmod(i, 4)
        bx = bx0 + c * (bw + 16)
        by = by0 + r * (bh + 14)
        col = (255, 255, 255) if lab not in ("=", "+") else _lighten(accent, 0.75)
        d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=14, fill=col)
        tcol = NAVY if col == (255, 255, 255) else accent
        tw = d.textlength(lab, font=font(24, bold=True))
        d.text((bx + bw / 2 - tw / 2, by + 14), lab, font=font(24, bold=True), fill=tcol)


# --------------------------------------------------------------------------- 7 donut
def draw_donut_panel(img, d, accent, rnd) -> None:
    _panel_bg(d)
    d.text((PX + 44, 44), "BUDGET SPLIT", font=font(20, bold=True), fill=accent)
    cx, cy, r = PX + 170, 330, 128
    parts = [("PAYROLL", accent, 34), ("TAXES", _lighten(accent, 0.4), 22),
             ("RENT", (148, 163, 184), 18), ("PROFIT", GREEN, 26)]
    start = -90
    for name, col, pct in parts:
        end = start + 360 * pct / 100
        d.pieslice([cx - r, cy - r, cx + r, cy + r], start, end, fill=col)
        start = end
    d.ellipse([cx - 72, cy - 72, cx + 72, cy + 72], fill=NAVY)
    t = "100%"
    tw = d.textlength(t, font=font(34, bold=True))
    d.text((cx - tw / 2, cy - 26), t, font=font(34, bold=True), fill=(255, 255, 255))
    # legend (kept clear of the right edge)
    lx, ly = cx + r + 24, cy - 84
    for name, col, pct in parts:
        d.rounded_rectangle([lx, ly, lx + 18, ly + 18], radius=4, fill=col)
        d.text((lx + 26, ly - 4), f"{name} {pct}%", font=font(16, bold=True), fill=(226, 232, 240))
        ly += 44


# --------------------------------------------------------------------------- 8 receipt
def draw_receipt_panel(img, d, accent, rnd) -> None:
    _panel_bg(d)
    rw = 250
    x0 = PX + (W - PX - rw) // 2
    y0, y1 = 36, H - 66
    d.rectangle([x0, y0, x0 + rw, y1], fill=PAPER)
    # zig-zag torn bottom
    step = 25
    pts = [(x0 + i * step, y1 + (14 if (i % 2) else 0)) for i in range(rw // step + 1)]
    d.polygon(pts + [(x0 + rw, y1), (x0, y1)], fill=PAPER)
    d.text((x0 + 16, y0 + 18), "RECEIPT", font=font(22, bold=True), fill=accent)
    d.line([(x0 + 16, y0 + 54), (x0 + rw - 16, y0 + 54)], fill=(203, 213, 225), width=1)
    items = ["Bank reconciliation", "Invoicing", "Payroll", "Sales tax"]
    y = y0 + 72
    total = 0
    for it in items:
        amt = rnd.randint(120, 900)
        total += amt
        d.text((x0 + 16, y), it, font=font(16), fill=NAVY_2)
        a = f"${amt}"
        tw = d.textlength(a, font=font(16, bold=True))
        d.text((x0 + rw - 16 - tw, y), a, font=font(16, bold=True), fill=NAVY_2)
        y += 40
    d.line([(x0 + 16, y + 8), (x0 + rw - 16, y + 8)], fill=accent, width=2)
    d.text((x0 + 16, y + 20), "TOTAL", font=font(19, bold=True), fill=NAVY)
    t = f"${total}"
    tw = d.textlength(t, font=font(24, bold=True))
    d.text((x0 + rw - 16 - tw, y + 16), t, font=font(24, bold=True), fill=accent)


# --------------------------------------------------------------------------- 9 checklist
def draw_clipboard_panel(img, d, accent, rnd) -> None:
    _panel_bg(d)
    x0, y0, x1, y1 = PX + 70, 66, W - 70, H - 66
    d.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=PAPER)
    d.rounded_rectangle([x0 + 90, y0 - 16, x1 - 90, y0 + 26], radius=12, fill=accent)
    d.text((x0 + 34, y0 + 46), "MONTH-END CLOSE", font=font(21, bold=True), fill=accent)
    rows = ["Reconcile bank", "Invoice clients", "Run payroll", "Review P&L"]
    y = y0 + 108
    for row in rows:
        d.rounded_rectangle([x0 + 34, y, x0 + 62, y + 28], radius=7, outline=GREEN, width=3)
        d.line([(x0 + 40, y + 14), (x0 + 46, y + 21), (x0 + 57, y + 7)], fill=GREEN, width=4, joint="curve")
        d.text((x0 + 78, y), row, font=font(21), fill=NAVY_2)
        d.line([(x0 + 34, y + 46), (x1 - 34, y + 46)], fill=(226, 232, 240), width=1)
        y += 66


# --------------------------------------------------------------------------- 10 business card
def draw_card_panel(img, d, accent, rnd) -> None:
    _panel_bg(d)
    x0, y0, x1, y1 = PX + 44, 110, W - 100, H - 150
    # back card
    back = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    bd = ImageDraw.Draw(back)
    bd.rounded_rectangle([0, 0, x1 - x0 - 1, y1 - y0 - 1], radius=24, fill=_lighten(accent, 0.55))
    back = back.rotate(-10, expand=True, resample=Image.Resampling.BICUBIC)
    img.paste(back, (x0 + 34, y0 - 14), back)
    # front card
    d.rounded_rectangle([x0, y0, x1, y1], radius=24, fill=accent)
    d.rounded_rectangle([x0 + 26, y0 + 74, x0 + 88, y0 + 128], radius=10, fill=(226, 232, 240))  # chip
    d.text((x0 + 26, y0 + 20), "QUICK ACCURATE BOOKS", font=font(19, bold=True), fill=(236, 254, 255))
    d.text((x0 + 26, y1 - 60), "••••  ••••  ••••  8597", font=font(23, bold=True), fill=(236, 254, 255))
    d.text((x0 + 26, y1 - 30), "BUSINESS  ·  THORNTON, CO", font=font(14, bold=True), fill=(204, 251, 241))


VARIANTS = [
    draw_ledger_panel,
    draw_bar_panel,
    draw_invoice_panel,
    draw_payroll_panel,
    draw_calendar_panel,
    draw_calculator_panel,
    draw_donut_panel,
    draw_receipt_panel,
    draw_clipboard_panel,
    draw_card_panel,
]


def render(path: str, headline: str, lane: str, accent, variant: int | None = None) -> None:
    seed = zlib.crc32(headline.encode("utf-8"))
    rnd = random.Random(seed)
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    if variant is None:
        variant = seed % len(VARIANTS)
    VARIANTS[variant % len(VARIANTS)](img, d, accent, rnd)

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
    for i, slug in enumerate(slugs):
        page = os.path.join(ROOT, slug + ".html")
        s = io.open(page, encoding="utf-8", errors="ignore").read()
        hm = re.search(r"(?is)<h1[^>]*>(.*?)</h1>", s)
        import html as htmlmod
        title = re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", "", hm.group(1)))).strip() if hm else slug
        lane, accent = lane_for(title, slug)
        stem = f"blog_{safe_slug(slug)}"
        rel = f"{stem}.png"
        # round-robin the illustration by index so every style is used evenly
        variant = i % len(VARIANTS)
        if not dry:
            if _card_v2 is not None:
                _card_v2.render_card(os.path.join(ROOT, rel), title, lane, accent, variant=variant)
            else:
                render(os.path.join(ROOT, rel), title, lane, accent, variant=variant)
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
        changed.append((slug, lane, (_card_v2.VARIANT_NAMES[variant] if _card_v2 is not None else VARIANTS[variant].__name__.replace("draw_", "").replace("_panel", "")),
                        os.path.getsize(os.path.join(ROOT, rel)) // 1024 if not dry else 0))

    if not dry:
        io.open(os.path.join(ROOT, "blog.html"), "w", encoding="utf-8", newline="").write(blog)

    for slug, lane, style, kb in changed:
        print(f"  {lane:20s} {style:10s} {kb:3d}KB  {slug[:52]}")
    print(f"\n{'would render' if dry else 'rendered'}: {len(changed)} images")
    return 0


if __name__ == "__main__":
    sys.exit(main())
