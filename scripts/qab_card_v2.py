#!/usr/bin/env python3
"""Quick Accurate Books blog card v2 — rich editorial card using the site fonts.

Same 1200x630 format, lane accent colors and 10 bookkeeping illustrations as the
original standardize_blog_images.py, but:
  * real Outfit (display) + Inter (text) fonts, matching the website
  * drawn at 2x and downsampled (crisp anti-aliased text and lines)
  * soft gradients, glow, dot-grid panel, rounded cards with drop shadows
  * tinted lane chip, accent rail, footer band with site URL

render_card(path, headline, lane, accent, variant) is the entry point.
"""
from __future__ import annotations

import math
import os
import random
import textwrap

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1200, 630
S = 2
PX = 748  # left edge of the navy illustration panel (design units)

CREAM = (250, 248, 243)
INK = (15, 23, 42)
NAVY_TOP = (19, 30, 52)
NAVY_BOT = (8, 14, 28)
PANEL_DOT = (34, 50, 78)
GREEN = (5, 150, 105)
PAPER = (255, 255, 255)
LINE = (226, 232, 240)
SLATE = (100, 116, 139)
MUTED = (148, 163, 184)
CHIP_TEXT = (255, 255, 255)

FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
_fonts: dict = {}


def F(size: int, weight: int = 700, fam: str = "outfit"):
    """Font in DESIGN units (multiplied by the supersample factor)."""
    key = (fam, size, weight)
    if key in _fonts:
        return _fonts[key]
    path = os.path.join(FONT_DIR, "Outfit.ttf" if fam == "outfit" else "Inter.ttf")
    if not os.path.exists(path):
        path = r"C:\Windows\Fonts\segoeuib.ttf"
    f = ImageFont.truetype(path, int(round(size * S)))
    try:
        if fam == "outfit":
            f.set_variation_by_axes([weight])
        else:
            f.set_variation_by_axes([min(32, max(14, int(size))), weight])
    except Exception:
        pass
    _fonts[key] = f
    return f


def mix(a, b, f: float):
    return tuple(int(round(a[i] + (b[i] - a[i]) * f)) for i in range(3))


class Pen:
    """ImageDraw wrapper that takes coordinates in design units."""

    def __init__(self, im: Image.Image):
        self.im = im
        self.d = ImageDraw.Draw(im)

    def rect(self, x0, y0, x1, y1, fill):
        self.d.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], fill=fill)

    def rrect(self, x0, y0, x1, y1, r, fill=None, outline=None, width=1, corners=None):
        kw = {}
        if corners is not None:
            kw["corners"] = corners
        self.d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=fill,
                                 outline=outline, width=int(round(width * S)) if outline else 0, **kw)

    def ellipse(self, x0, y0, x1, y1, fill=None, outline=None, width=1):
        self.d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=fill, outline=outline,
                       width=int(round(width * S)) if outline else 0)

    def line(self, pts, fill, width=1):
        self.d.line([(x * S, y * S) for x, y in pts], fill=fill, width=max(1, int(round(width * S))),
                    joint="curve")

    def pie(self, x0, y0, x1, y1, start, end, fill):
        self.d.pieslice([x0 * S, y0 * S, x1 * S, y1 * S], start=start, end=end, fill=fill)

    def poly(self, pts, fill):
        self.d.polygon([(x * S, y * S) for x, y in pts], fill=fill)

    def text(self, x, y, t, f, fill, anchor=None):
        self.d.text((x * S, y * S), t, font=f, fill=fill, anchor=anchor)

    def tlen(self, t, f) -> float:
        return self.d.textlength(t, font=f) / S


def new_tile(w: int, h: int):
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    return im, Pen(im)


def place(canvas: Image.Image, tile: Image.Image, x: float, y: float, angle: float = 0.0,
          blur: float = 12, dy: float = 10, opacity: int = 135) -> None:
    """Alpha-composite a tile (optionally rotated) with a soft drop shadow. x/y in design units."""
    t = tile.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC) if angle else tile
    pad = int(blur * 2.6 * S)
    alpha = Image.new("L", (t.width + 2 * pad, t.height + 2 * pad), 0)
    alpha.paste(t.split()[3], (pad, pad))
    alpha = alpha.filter(ImageFilter.GaussianBlur(blur * S))
    alpha = alpha.point(lambda v: int(v * opacity / 255))
    shadow = Image.new("RGBA", alpha.size, (2, 6, 23, 0))
    shadow.putalpha(alpha)
    sx, sy = int(x * S) - pad, int(y * S) - pad + int(dy * S)
    if sx < 0:
        shadow = shadow.crop((-sx, 0, shadow.width, shadow.height))
        sx = 0
    if sy < 0:
        shadow = shadow.crop((0, -sy, shadow.width, shadow.height))
        sy = 0
    canvas.alpha_composite(shadow, dest=(sx, sy))
    canvas.alpha_composite(t, dest=(max(0, int(x * S)), max(0, int(y * S))))


def wrap_width(text: str, f, max_w: float) -> list[str]:
    """Greedy word-wrap measured with the real font (design units)."""
    words = text.split()
    lines, cur = [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if ImageDraw.Draw(Image.new("RGB", (10, 10))).textlength(trial, font=f) / S <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


# --------------------------------------------------------------------------- panel background
def _panel(canvas: Image.Image, accent) -> None:
    """Navy vertical gradient + dot grid + accent glow, from PX to the right edge."""
    d = ImageDraw.Draw(canvas)
    for yy in range(int(0 * S), int(H * S)):
        f = yy / (H * S - 1)
        col = mix(NAVY_TOP, NAVY_BOT, f)
        d.line([(PX * S, yy), (W * S, yy)], fill=col + (255,))
    # accent glow behind the illustration
    glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = PX + (W - PX) // 2, H // 2 - 30
    gd.ellipse([(cx - 250) * S, (cy - 230) * S, (cx + 250) * S, (cy + 230) * S],
               fill=accent + (74,))
    glow = glow.filter(ImageFilter.GaussianBlur(95 * S))
    canvas.alpha_composite(glow)
    # dot grid
    p = Pen(canvas)
    for y in range(int(28), H - 96, 26):
        for x in range(PX + 26, W - 14, 26):
            p.ellipse(x - 1.3, y - 1.3, x + 1.3, y + 1.3, fill=PANEL_DOT + (255,))


# --------------------------------------------------------------------------- illustrations
def draw_ledger(canvas, accent, rnd):
    tile, T = new_tile(330, 384)
    T.rrect(0, 0, 330, 384, 18, fill=PAPER)
    T.rrect(0, 0, 330, 52, 18, fill=accent, corners=(True, True, False, False))
    T.text(20, 14, "LEDGER", F(21, 800), (255, 255, 255))
    y = 68
    for _ in range(6):
        T.text(20, y, f"{rnd.randint(1, 12):02d}/{rnd.randint(1, 28):02d}", F(15, 500, "inter"), SLATE)
        amt = f"${rnd.randint(120, 9800):,}"
        T.text(310, y, amt, F(16, 700, "inter"), INK, anchor="ra")
        T.line([(20, y + 30), (310, y + 30)], LINE, 1)
        y += 44
    T.rrect(20, y + 4, 310, y + 7, 1.5, fill=accent)
    place(canvas, tile, PX + 52, 72, angle=-6)
    # rising profit line
    P = Pen(canvas)
    pts = []
    for i in range(9):
        x = PX + 52 + i * 44
        yy = H - 150 - int(74 * (i / 8) ** 1.6) - rnd.randint(-6, 6)
        pts.append((x, yy))
    P.line(pts, GREEN + (255,), 5)
    x, y = pts[-1]
    P.ellipse(x - 10, y - 10, x + 10, y + 10, fill=GREEN + (255,), outline=(255, 255, 255), width=3)


def draw_bars(canvas, accent, rnd):
    P = Pen(canvas)
    P.text(PX + 52, 50, "PROFIT BY MONTH", F(19, 800), accent)
    base_y = 486
    for gy in (base_y - 120, base_y - 240):
        P.line([(PX + 44, gy), (W - 40, gy)], (30, 44, 68), 1)
    nb, bw, gap = 6, 44, 20
    x = PX + 60
    for i in range(nb):
        h = 84 + i * 44 + rnd.randint(-8, 8)
        col = GREEN if i == nb - 1 else accent
        P.rrect(x, base_y - h, x + bw, base_y, 9, fill=col + (255,), corners=(True, True, False, False))
        val = f"{h * 45:,}"
        P.text(x + bw / 2, base_y - h - 26, val, F(14, 700, "inter"), (226, 232, 240), anchor="ma")
        x += bw + gap
    P.line([(PX + 46, base_y), (W - 40, base_y)], SLATE, 2)
    months = "JAN   FEB   MAR   APR   MAY   JUN".split()
    x = PX + 60
    for m in months:
        P.text(x + bw / 2, base_y + 14, m, F(12, 600, "inter"), SLATE, anchor="ma")
        x += bw + gap


def draw_invoice(canvas, accent, rnd):
    tile, T = new_tile(330, 404)
    T.rrect(0, 0, 330, 404, 18, fill=PAPER)
    T.rrect(0, 0, 330, 54, 18, fill=accent, corners=(True, True, False, False))
    T.text(20, 15, "INVOICE  #1042", F(21, 800), (255, 255, 255))
    rows = [("Bookkeeping", rnd.randint(600, 1400)), ("Payroll", rnd.randint(300, 900)),
            ("Cleanup", rnd.randint(400, 1200))]
    y = 80
    total = 0
    for name, amt in rows:
        T.text(20, y, name, F(17, 500, "inter"), INK)
        T.text(310, y, f"${amt:,}", F(17, 700, "inter"), INK, anchor="ra")
        T.line([(20, y + 28), (310, y + 28)], LINE, 1)
        y += 48
        total += amt
    T.line([(20, y + 6), (310, y + 6)], accent, 2)
    T.text(20, y + 20, "TOTAL", F(19, 800), INK)
    T.text(310, y + 14, f"${total:,}", F(25, 800), accent, anchor="ra")
    # PAID stamp (own tile, rotated)
    stamp, Sd = new_tile(154, 66)
    Sd.rrect(3, 3, 151, 63, 12, outline=GREEN, width=5)
    Sd.text(77, 12, "PAID", F(32, 800), GREEN, anchor="ma")
    st = stamp.rotate(12, expand=True, resample=Image.Resampling.BICUBIC)
    tile.alpha_composite(st, dest=(int(118 * S), int(292 * S)))
    place(canvas, tile, PX + 42, 40, angle=-5)


def draw_payroll(canvas, accent, rnd):
    tile, T = new_tile(320, 384)
    T.rrect(0, 0, 320, 384, 18, fill=PAPER)
    T.rrect(0, 0, 320, 52, 18, fill=accent, corners=(True, True, False, False))
    T.text(20, 14, "PAYROLL RUN", F(21, 800), (255, 255, 255))
    gross = rnd.randint(3800, 6200)
    tax = int(gross * 0.22)
    net = gross - tax
    rows = [("Gross pay", f"${gross:,}"), ("Taxes held", f"-${tax:,}"), ("Net pay", f"${net:,}")]
    y = 80
    for i, (name, amt) in enumerate(rows):
        bold = i == 2
        T.text(20, y, name, F(17, 700 if bold else 500, "inter"), INK)
        T.text(300, y, amt, F(17, 700, "inter"), accent if bold else INK, anchor="ra")
        T.line([(20, y + 30), (300, y + 30)], LINE, 1)
        y += 52
    y += 10
    for i in range(4):
        w = int((320 - 40) * (0.42 + 0.16 * i))
        T.rrect(20, y, 20 + w, y + 10, 5, fill=mix(accent, (255, 255, 255), 0.62))
        y += 24
    place(canvas, tile, PX + 46, 46, angle=4)
    P = Pen(canvas)
    P.ellipse(W - 104, H - 190, W - 44, H - 130, fill=GREEN + (255,), outline=(255, 255, 255), width=3)
    P.line([(W - 88, H - 162), (W - 78, H - 151), (W - 59, H - 172)], (255, 255, 255), 5)


def draw_calendar(canvas, accent, rnd):
    tile, T = new_tile(342, 386)
    T.rrect(0, 0, 342, 386, 18, fill=PAPER)
    T.rrect(0, 0, 342, 52, 18, fill=accent, corners=(True, True, False, False))
    T.text(20, 14, "DUE DATES", F(21, 800), (255, 255, 255))
    cols = 7
    cw = (342 - 32) / cols
    x0, top = 16, 70
    for c, wd in enumerate("SMTWTFS"):
        T.text(x0 + c * cw + cw / 2, top, wd, F(11, 700, "inter"), SLATE, anchor="ma")
    start_y = top + 26
    for r in range(5):
        for c in range(cols):
            day = r * 7 + c + 1
            if day > 31:
                continue
            col = INK if c < 5 else (203, 213, 225)
            T.text(x0 + c * cw + cw / 2, start_y + r * 54, str(day), F(15, 600, "inter"), col, anchor="ma")
    dr, dc = 2, 4  # day 19
    cxx = x0 + dc * cw + cw / 2
    cyy = start_y + dr * 54 + 8
    T.ellipse(cxx - 20, cyy - 20, cxx + 20, cyy + 20, outline=accent, width=4)
    place(canvas, tile, PX + 42, 52, angle=-4)
    P = Pen(canvas)
    P.text(PX + 60, H - 104, "CLOSE BY THE 10TH", F(21, 800), GREEN)


def draw_calculator(canvas, accent, rnd):
    w, h = 236, 448
    tile, T = new_tile(w, h)
    T.rrect(0, 0, w, h, 34, fill=accent)
    T.rrect(22, 22, w - 22, 112, 16, fill=(5, 10, 25))
    val = f"{rnd.randint(10, 90) * 1000 + rnd.randint(100, 999):,}"
    T.text(w - 40, 38, val, F(38, 700, "inter"), (226, 232, 240), anchor="ra")
    bx0, by0 = 22, 138
    bw = (w - 44 - 3 * 14) / 4
    bh = 56
    labels = ["7", "8", "9", "÷", "4", "5", "6", "×", "1", "2", "3", "-", "0", ".", "=", "+"]
    for i, lab in enumerate(labels):
        r, c = divmod(i, 4)
        bx = bx0 + c * (bw + 14)
        by = by0 + r * (bh + 13)
        hot = lab in ("=", "+")
        col = mix(accent, (255, 255, 255), 0.74) if hot else (255, 255, 255)
        T.rrect(bx, by, bx + bw, by + bh, 14, fill=col)
        T.text(bx + bw / 2, by + 14, lab, F(22, 800), accent if hot else INK, anchor="ma")
    place(canvas, tile, PX + 108, 50, angle=0)


def draw_donut(canvas, accent, rnd):
    P = Pen(canvas)
    P.text(PX + 52, 50, "BUDGET SPLIT", F(19, 800), accent)
    cx, cy, r = PX + 168, 318, 122
    tile, T = new_tile(2 * r, 2 * r)
    parts = [("PAYROLL", accent, 34), ("TAXES", mix(accent, (255, 255, 255), 0.42), 22),
             ("RENT", (148, 163, 184), 18), ("PROFIT", GREEN, 26)]
    start = -90
    for name, col, pct in parts:
        end = start + 360 * pct / 100
        T.pie(0, 0, 2 * r, 2 * r, start, end, fill=col + (255,))
        start = end
    # punch out the middle
    d = ImageDraw.Draw(tile)
    hole = r * 0.56
    d.ellipse([(r - hole) * S, (r - hole) * S, (r + hole) * S, (r + hole) * S], fill=(0, 0, 0, 0))
    place(canvas, tile, cx - r, cy - r, blur=10, dy=8, opacity=120)
    P.text(cx, cy - 20, "100%", F(32, 800), (255, 255, 255), anchor="ma")
    lx, ly = cx + r + 22, cy - 82
    for name, col, pct in parts:
        P.rrect(lx, ly, lx + 16, ly + 16, 4, fill=col + (255,))
        P.text(lx + 24, ly - 4, f"{name} {pct}%", F(15, 700, "inter"), (226, 232, 240))
        ly += 42


def draw_receipt(canvas, accent, rnd):
    rw, rh = 254, 466
    tile, T = new_tile(rw, rh)
    T.rect(0, 0, rw, rh - 22, PAPER)
    step = 26
    pts = [(i * step, rh - 22 + (14 if i % 2 else 0)) for i in range(rw // step + 1)]
    pts += [(rw, rh - 22), (0, rh - 22)]
    T.poly(pts, PAPER + (255,))
    T.text(18, 18, "RECEIPT", F(22, 800), accent)
    T.line([(18, 56), (rw - 18, 56)], LINE, 1)
    items = ["Bank reconciliation", "Invoicing", "Payroll", "Sales tax"]
    y = 76
    total = 0
    for it in items:
        amt = rnd.randint(120, 900)
        total += amt
        T.text(18, y, it, F(15, 500, "inter"), INK)
        T.text(rw - 18, y, f"${amt}", F(15, 700, "inter"), INK, anchor="ra")
        y += 42
    T.line([(18, y + 6), (rw - 18, y + 6)], accent, 2)
    T.text(18, y + 20, "TOTAL", F(18, 800), INK)
    T.text(rw - 18, y + 14, f"${total}", F(24, 800), accent, anchor="ra")
    place(canvas, tile, PX + (W - PX - rw) // 2, 46, angle=0)


def draw_clipboard(canvas, accent, rnd):
    w, h = 314, 500
    tile, T = new_tile(w, h)
    T.rrect(0, 0, w, h, 24, fill=PAPER)
    T.rrect(w / 2 - 62, -14, w / 2 + 62, 28, 14, fill=accent)
    T.text(30, 50, "MONTH-END CLOSE", F(20, 800), accent)
    rows = ["Reconcile bank", "Invoice clients", "Run payroll", "Review P&L"]
    y = 106
    for row in rows:
        T.rrect(30, y, 60, y + 30, 8, outline=GREEN, width=3)
        T.line([(37, y + 15), (43, y + 22), (54, y + 8)], GREEN, 4)
        T.text(76, y + 1, row, F(18, 600, "inter"), INK)
        T.line([(30, y + 50), (w - 30, y + 50)], LINE, 1)
        y += 72
    place(canvas, tile, PX + 72, 60, angle=0)


def draw_card(canvas, accent, rnd):
    w, h = 372, 226
    back, B = new_tile(w, h)
    B.rrect(0, 0, w, h, 26, fill=mix(accent, (255, 255, 255), 0.5))
    place(canvas, back, PX + 48, 96, angle=-8, blur=10, opacity=90)
    front, Fp = new_tile(w, h)
    Fp.rrect(0, 0, w, h, 26, fill=accent)
    Fp.rrect(26, 76, 88, 128, 10, fill=(226, 232, 240))
    Fp.text(26, 22, "QUICK ACCURATE BOOKS", F(19, 800), (236, 254, 255))
    Fp.text(26, h - 62, "••••  ••••  ••••  8597", F(22, 700, "inter"), (236, 254, 255))
    Fp.text(26, h - 30, "BUSINESS  ·  THORNTON, CO", F(13, 700, "inter"), (214, 250, 240))
    place(canvas, front, PX + 30, 126, angle=0)


VARIANTS = [draw_ledger, draw_bars, draw_invoice, draw_payroll, draw_calendar,
            draw_calculator, draw_donut, draw_receipt, draw_clipboard, draw_card]
VARIANT_NAMES = ["ledger", "bars", "invoice", "payroll", "calendar",
                 "calculator", "donut", "receipt", "clipboard", "card"]


# --------------------------------------------------------------------------- main render
def render_card(path: str, headline: str, lane: str, accent, variant: int | None = None) -> None:
    seed = __import__("zlib").crc32(headline.encode("utf-8"))
    rnd = random.Random(seed)
    if variant is None:
        variant = seed % len(VARIANTS)
    variant %= len(VARIANTS)

    canvas = Image.new("RGBA", (W * S, H * S), CREAM + (255,))
    # cream left area: subtle vertical gradient
    d = ImageDraw.Draw(canvas)
    for yy in range(0, H * S):
        f = yy / (H * S - 1)
        col = mix((252, 250, 246), (247, 244, 237), f)
        d.line([(0, yy), (PX * S, yy)], fill=col + (255,))
    # faint dot texture on the cream side
    cp = Pen(canvas)
    for y in range(28, H - 96, 30):
        for x in range(34, PX - 20, 30):
            cp.ellipse(x - 1.2, y - 1.2, x + 1.2, y + 1.2, fill=(233, 229, 220, 255))

    _panel(canvas, accent)
    VARIANTS[variant](canvas, accent, rnd)

    P = Pen(canvas)
    # accent rail
    P.rect(0, 0, 10, H, accent + (255,))

    # lane chip
    chip_f = F(15, 800)
    cw = P.tlen(lane, chip_f) + 36
    P.rrect(56, 52, 56 + cw, 84, 16, fill=accent + (255,))
    P.text(56 + 18, 58, lane, chip_f, CHIP_TEXT + (255,))

    # headline, auto-fitted to the left column
    max_w, max_lines = 600, 4
    chosen = None
    for size in (58, 54, 50, 46, 42, 38, 34, 30):
        f = F(size, 800)
        lines = wrap_width(headline.strip(), f, max_w)
        if len(lines) <= max_lines:
            chosen = (size, f, lines)
            break
    if chosen is None:
        size, f = 30, F(30, 800)
        chosen = (size, f, wrap_width(headline.strip(), f, max_w)[:max_lines])
    size, f, lines = chosen
    y = 116
    for line in lines:
        P.text(54, y, line, f, INK + (255,))
        y += int(size * 1.1)
    P.rrect(56, y + 14, 152, y + 22, 4, fill=accent + (255,))

    # footer band
    P.rect(0, H - 92, W, H, (11, 18, 33, 255))
    P.rect(0, H - 95, W, H - 92, accent + (255,))
    P.text(56, H - 70, "Quick Accurate Books", F(25, 800), (255, 255, 255))
    P.text(56, H - 36, "Bookkeeping  ·  Thornton, Colorado  ·  303-803-8597", F(15, 500, "inter"),
           (147, 163, 184))
    P.text(W - 40, H - 52, "quickaccuratebooks.com", F(15, 600, "inter"), accent,
           anchor="ra")

    out = canvas.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    out.save(path, "PNG", optimize=True)
