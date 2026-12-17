#!/usr/bin/env python3
"""Generate short looping hero clips for Quick Accurate Books blog posts with WanGP (LTX-Video distilled).

Writes C:/Users/billy/quick-accurate-books/video/<slug>.mp4 (1280x704, 30 fps, 2.7 s).

Run with the WanGP venv python:
    C:/Users/billy/Wan2GP/.venv/Scripts/python.exe scripts/qab_blog_clips.py [--only slug] [--limit N] [--dry]
"""
from __future__ import annotations

import argparse
import io
import os
import re
import shutil
import subprocess
import sys
import time
import zlib
from pathlib import Path

QAB = Path(r"C:/Users/billy/quick-accurate-books")
VIDDIR = QAB / "video"
OUT = Path(r"C:/Users/billy/Wan2GP/outputs_qab_blog")
WAN = Path(r"C:/Users/billy/Wan2GP")

# lane -> list of prompts (chosen deterministically per post)
PROMPTS = {
    "BOOKKEEPING": [
        "Cozy small business office desk at golden hour: an open ledger with neat columns of figures, a coffee mug, a calculator and a laptop glow, slow cinematic push-in, shallow depth of field, crisp detail, sharp focus",
        "Close-up of an accountant's hands turning a ledger page beside a laptop showing a profit chart, warm morning light through a window, slow dolly, cinematic, crisp detail, sharp focus",
        "Clean modern desk with a notebook, a calculator and a small green plant, soft window light, slow pan, cinematic, crisp detail, sharp focus",
        "Small business owner sipping coffee while reviewing monthly reports at a wooden desk, warm lamp light, slow push-in, cinematic, crisp detail",
    ],
    "FRANCHISES": [
        "Modern franchise storefront at dusk with warm window lights, a manager closing up while a laptop with spreadsheets glows inside, slow dolly, cinematic, crisp detail, sharp focus",
        "Busy franchise cafe counter with a cash register and receipts, warm evening light, slow push-in, cinematic, crisp detail, sharp focus",
        "Neat franchise back office with binders and a computer screen showing a monthly sales chart, warm light, slow pan, cinematic, crisp detail",
    ],
    "AUTO SHOPS": [
        "Auto repair shop front desk with invoices, a key rack and a calculator, late afternoon light through the open garage bay, slow push-in, cinematic, crisp detail, sharp focus",
        "Mechanic's hands holding a clipboard with repair invoices inside an auto shop, a car on the lift blurred behind, warm light, slow dolly, cinematic, crisp detail",
        "A car in an auto repair garage with a tool chest and a laptop showing accounting software on a workbench, golden hour, slow pan, cinematic, crisp detail",
    ],
    "TAX & DEDUCTIONS": [
        "Tax season desk with neatly stacked receipts, labeled folders and a calculator, warm desk lamp light, slow push-in, cinematic, crisp detail, sharp focus",
        "Hands filing receipts into labeled folders on a wooden desk, warm afternoon light, slow dolly, cinematic, crisp detail, sharp focus",
        "Close-up of a calculator and a coffee cup next to a tax form on a tidy desk, soft lamp light, slow push-in, cinematic, crisp detail",
    ],
    "CASH FLOW": [
        "Small business owner at a laptop studying a rising green cash flow chart, warm evening office light, slow push-in, cinematic, crisp detail, sharp focus",
        "Restaurant back office desk with receipts, a calculator and coffee, warm evening light, slow push-in, cinematic, crisp detail, sharp focus",
        "Close-up of a laptop screen showing a green cash flow graph in a dim office with a warm desk lamp, slow dolly, cinematic, crisp detail",
    ],
    "MANUFACTURING": [
        "Factory floor seen through an office window, a desk in the foreground with a spreadsheet on the monitor, golden hour light, slow push-in, cinematic, crisp detail, sharp focus",
        "Manufacturing workshop with a clipboard and calculator on a workbench, machinery blurred behind, warm light, slow dolly, cinematic, crisp detail",
        "Warehouse aisle of tall shelves with a tablet showing inventory numbers on a cart, dramatic warm light, slow pan, cinematic, crisp detail",
    ],
    "FORECASTING": [
        "Desk with a laptop showing a rising bar chart and a cup of coffee, cozy office at dusk, slow push-in, cinematic, crisp detail, sharp focus",
        "Hands drawing a growth line on a glass board in a modern office, warm evening light, slow dolly, cinematic, crisp detail, sharp focus",
        "Close-up of a financial dashboard on a monitor with green charts, a keyboard and a plant, soft morning light, slow push-in, cinematic",
    ],
    "PROFIT & LOSS": [
        "Desk with a laptop showing a rising profit bar chart and a cup of coffee, cozy office at dusk, slow push-in, cinematic, crisp detail, sharp focus",
        "Close-up of a financial dashboard on a monitor with green charts and a keyboard, soft morning light, slow dolly, cinematic, crisp detail",
        "Hands writing notes beside a laptop showing a profit and loss statement, warm desk lamp, slow push-in, cinematic, crisp detail",
    ],
    "LAW FIRMS": [
        "Law office desk with a leather-bound ledger, a fountain pen and a laptop showing figures, warm lamp light, slow cinematic dolly, crisp detail, sharp focus",
        "Wood-paneled law office with bookshelves and an open desk ledger under a brass lamp, slow push-in, cinematic, crisp detail",
        "Close-up of a fountain pen marking a law firm's accounting ledger, warm window light, slow dolly, cinematic, crisp detail",
    ],
    "AUDITS": [
        "Magnifying glass over ledger pages beside a calculator on a dark wooden desk, warm desk lamp, slow push-in, cinematic, crisp detail, sharp focus",
        "Auditor's hands sorting invoices into a folder with a laptop showing a pie chart, bright modern office, slow dolly, cinematic, crisp detail",
        "Close-up of financial statements with a magnifying glass, a coffee cup and glasses, warm light, slow push-in, cinematic, crisp detail",
    ],
    "SALONS & SPAS": [
        "Salon reception desk with a tablet showing bookings, soft warm light, green plants, slow push-in, cinematic, crisp detail, sharp focus",
        "Spa reception counter with an appointment book and a cash register, calm warm lighting, slow pan, cinematic, crisp detail, sharp focus",
        "Stylist chair by a sunlit window in a modern salon, a reception laptop blurred in the foreground, slow dolly, cinematic, crisp detail",
    ],
    "REMOTE BOOKKEEPING": [
        "Home office desk with a laptop showing a video call and spreadsheets, morning light through blinds, slow push-in, cinematic, crisp detail, sharp focus",
        "Person working on a laptop at a kitchen table with coffee and a notebook, warm morning light, slow dolly, cinematic, crisp detail, sharp focus",
        "Laptop on a couch cushion with a coffee cup and a phone showing spreadsheets, cozy evening light, slow push-in, cinematic, crisp detail",
    ],
    "QUICKBOOKS": [
        "Laptop on a clean white desk showing an accounting software dashboard, a plant and a coffee, morning light, slow push-in, cinematic, crisp detail, sharp focus",
        "Close-up of a laptop screen with a bookkeeping dashboard and charts, hands typing, warm office light, slow dolly, cinematic, crisp detail",
        "Modern office desk with a laptop, a notebook and a coffee, big window behind with soft daylight, slow push-in, cinematic, crisp detail",
    ],
    "RETAIL": [
        "Boutique retail shop counter with a cash register and receipts, warm lights, slow dolly, cinematic, crisp detail, sharp focus",
        "Retail store aisle with shelves of products and a tablet showing sales data in the foreground, warm light, slow pan, cinematic, crisp detail",
        "Close-up of a shop checkout counter with a card reader and a receipt printer, warm evening light, slow push-in, cinematic, crisp detail",
    ],
    "CONTRACTORS": [
        "Contractor's pickup truck with a clipboard of invoices on the tailgate at a construction site, golden hour, slow push-in, cinematic, crisp detail, sharp focus",
        "Construction site office trailer desk with blueprints, a calculator and coffee, warm evening light, slow dolly, cinematic, crisp detail",
        "New home under construction with a workbench and paperwork in the foreground, golden hour light, slow pan, cinematic, crisp detail",
    ],
    "ACCOUNTS RECEIVABLE": [
        "Stack of invoice envelopes beside a laptop on a wooden desk, warm window light, slow push-in, cinematic, crisp detail, sharp focus",
        "Close-up of a hand stamping PAID on an invoice at a wooden desk, warm light, slow dolly, cinematic, crisp detail, sharp focus",
        "Checkbook and a laptop showing an accounts receivable list on a tidy desk, soft lamp light, slow push-in, cinematic, crisp detail",
    ],
    "NONPROFITS": [
        "Nonprofit office desk with a donation ledger and a laptop showing charts, warm daylight, slow pan, cinematic, crisp detail, sharp focus",
        "Community center office with volunteers sorting donation envelopes in the background, a desk with a laptop in the foreground, warm light, slow push-in, cinematic",
        "Close-up of a donation ledger with a pen and a calculator on a wooden desk, warm light, slow dolly, cinematic, crisp detail",
    ],
    "COSTLY MISTAKES": [
        "Scattered receipts, a calculator and a spilled coffee mug on a cluttered desk, dramatic warm light, slow push-in, cinematic, crisp detail, sharp focus",
        "Messy desk with piles of unsorted invoices and a laptop glowing in a dark office, slow dolly, cinematic, crisp detail",
        "Close-up of crumpled receipts and a calculator on a dark desk, moody warm lamp light, slow push-in, cinematic, crisp detail",
    ],
    "GETTING FOUND": [
        "Small business owner at a laptop in a sunlit office looking at search results, slow push-in, cinematic, crisp detail, sharp focus",
        "Close-up of a laptop screen showing a local map and search bar in a modern office, slow dolly, cinematic, crisp detail",
        "Cozy cafe table with a laptop open on a local business page and a coffee, warm afternoon light, slow push-in, cinematic, crisp detail",
    ],
}
DEFAULT_PROMPTS = PROMPTS["BOOKKEEPING"]


def load_posts() -> list[dict]:
    sys.path.insert(0, str(QAB / "scripts"))
    import html as htmlmod
    import standardize_blog_images as sb

    blog = io.open(QAB / "blog.html", encoding="utf-8", errors="ignore").read()
    slugs = [s for s in dict.fromkeys(re.findall(r'href="/([a-z0-9\-]+)"', blog))
             if os.path.exists(QAB / (s + ".html")) and s not in ("blog", "glossary")]
    posts = []
    for i, slug in enumerate(slugs):
        page = (QAB / (slug + ".html")).read_text(encoding="utf-8", errors="ignore")
        hm = re.search(r"(?is)<h1[^>]*>(.*?)</h1>", page)
        title = re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", "", hm.group(1)))).strip() if hm else slug
        lane, _ = sb.lane_for(title, slug)
        posts.append({"i": i, "slug": slug, "title": title, "lane": lane})
    return posts


def prompt_for(p: dict) -> tuple[str, int]:
    plist = PROMPTS.get(p["lane"], DEFAULT_PROMPTS)
    seed_base = zlib.crc32(p["slug"].encode()) % 100000
    return plist[p["i"] % len(plist)], seed_base + 1000


def free_ollama(wait_s: int = 25) -> None:
    """Unload anything Ollama has resident: a single llama3.2:3b holds ~9.7 GB and
    starves WanGP's VAE into CPU tiling (5+ min per tile instead of ~40 s per clip)."""
    import json
    import urllib.request
    base = "http://127.0.0.1:11434"

    def ps() -> list:
        try:
            with urllib.request.urlopen(base + "/api/ps", timeout=5) as r:
                return json.loads(r.read().decode("utf-8")).get("models", []) or []
        except Exception:
            return []

    def gpu_used() -> int:
        try:
            cp = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                capture_output=True, text=True, timeout=10)
            return int(cp.stdout.strip().splitlines()[0])
        except Exception:
            return -1

    models = ps()
    if not models:
        return
    print("OLLAMA resident:", [m.get("name") for m in models], "gpu", gpu_used(), "MiB -> unloading", flush=True)
    for m in models:
        try:
            req = urllib.request.Request(base + "/api/generate", method="POST",
                                         data=json.dumps({"model": m.get("name"), "keep_alive": 0}).encode(),
                                         headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=30).read()
        except Exception as ex:
            print("  unload err", m.get("name"), ex, flush=True)
    t0 = time.time()
    while time.time() - t0 < wait_s:
        if not ps():
            break
        time.sleep(2)
    print("GPU after unload:", gpu_used(), "MiB (ps:", [m.get("name") for m in ps()], ")", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    posts = load_posts()
    if args.only:
        posts = [p for p in posts if p["slug"] == args.only or p["slug"].startswith(args.only)]
    todo = [p for p in posts if not (VIDDIR / (p["slug"] + ".mp4")).exists()]
    if args.limit:
        todo = todo[:args.limit]
    print(f"posts={len(posts)} todo={len(todo)}", flush=True)
    if args.dry:
        for p in todo:
            pr, sd = prompt_for(p)
            print(p["i"], p["lane"], "|", p["slug"][:50], "| seed", sd, "|", pr[:70], flush=True)
        return 0
    if not todo:
        print("nothing to do")
        return 0

    VIDDIR.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    sys.path.insert(0, str(WAN))
    free_ollama()
    from shared.api import init

    t0 = time.time()
    session = init(root=WAN, cli_args=["--attention", "sdpa"], console_output=True, output_dir=OUT)
    print("INIT_OK", round(time.time() - t0, 1), "s", flush=True)

    done = 0
    for p in todo:
        prompt, seed = prompt_for(p)
        print(f"\n===== [{p['i']}] {p['lane']} | {p['slug']} =====", flush=True)
        try:
            free_ollama()
            s = session.get_default_settings("ltxv_distilled")
            s.update({"prompt": prompt, "resolution": "1280x704", "video_length": 81,
                      "num_inference_steps": 7, "seed": seed})
            t = time.time()
            res = session.submit_task(s).result()
            ok = getattr(res, "success", False)
            files = getattr(res, "generated_files", None) or []
            print(f"RESULT success={ok} wall={round(time.time() - t, 1)}s files={files}", flush=True)
            if not ok:
                for e in (getattr(res, "errors", None) or []):
                    print("ERR:", getattr(e, "message", e), flush=True)
                continue
            src = None
            for f in files:
                f = str(f)
                if f.lower().endswith(".mp4") and os.path.exists(f):
                    src = f
                    break
            if not src:
                cand = sorted(OUT.glob("*.mp4"), key=lambda q: q.stat().st_mtime, reverse=True)
                src = str(cand[0]) if cand else None
            if not src:
                print("NO MP4 FOUND", flush=True)
                continue
            dst = VIDDIR / (p["slug"] + ".mp4")
            # compress: WanGP writes ~6.6 MB; a web hero only needs ~150-250 KB
            ff = shutil.which("ffmpeg") or r"C:\Users\billy\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-full_build\bin\ffmpeg.exe"
            tmp = VIDDIR / (p["slug"] + ".raw.mp4")
            shutil.copyfile(src, tmp)
            cp = subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(tmp), "-an", "-c:v", "libx264",
                                 "-preset", "slow", "-crf", "26", "-pix_fmt", "yuv420p",
                                 "-movflags", "+faststart", str(dst)], capture_output=True, text=True, timeout=300)
            try:
                tmp.unlink()
            except OSError:
                pass
            if cp.returncode != 0 or not dst.exists():
                print("COMPRESS FAILED:", cp.stderr[-300:], flush=True)
                shutil.copyfile(src, dst)
            try:
                os.remove(src)
            except OSError:
                pass
            print("SAVED", dst, dst.stat().st_size, "bytes", flush=True)
            done += 1
        except Exception as ex:
            print("EXC", type(ex).__name__, ex, flush=True)
        print(f"PROGRESS {done}/{len(todo)}", flush=True)

    print("\nALL_DONE", done, "of", len(todo), "in", round(time.time() - t0, 1), "s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
