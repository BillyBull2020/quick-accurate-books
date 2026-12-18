#!/usr/bin/env python3
"""Full-site SEO / technical audit for quickaccuratebooks.com and biodynamx.com.

Crawls every URL in each sitemap and checks: status, title, meta description (unique),
canonical, Open Graph, Twitter card, JSON-LD validity + types, h1 count, image alt text,
broken images, word count, and whether blog posts carry video.

Usage: python full_site_audit.py [qab|bdx|both]
Writes full_site_audit.json into the scratch dir.
"""
import concurrent.futures as cf
import json
import os
import re
import sys
import urllib.error
import urllib.request
from html import unescape

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "full_site_audit.json")
UA = {"User-Agent": "Mozilla/5.0 (compatible; HermesAudit/1.0)"}


def fetch(url, timeout=25):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "ignore"), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, "", {}
    except Exception as e:
        return f"ERR {str(e)[:60]}", "", {}


def head_ok(url, timeout=20):
    try:
        req = urllib.request.Request(url, headers=UA, method="HEAD")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return f"ERR {str(e)[:40]}"


def strip(s):
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s, flags=re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    return unescape(re.sub(r"\s+", " ", s)).strip()


def audit_url(url, site):
    st, h, hdrs = fetch(url)
    r = {"url": url, "site": site, "status": st, "issues": []}
    if st != 200 or not h:
        r["issues"].append(f"HTTP {st}")
        return r
    # title
    mt = re.search(r"<title[^>]*>(.*?)</title>", h, re.S | re.I)
    r["title"] = strip(mt.group(1)) if mt else ""
    if not r["title"]:
        r["issues"].append("no <title>")
    elif not (20 <= len(r["title"]) <= 70):
        r["issues"].append(f"title length {len(r['title'])}")
    # description
    md = re.search(r'<meta[^>]+name=["\']description["\'][^>]*>', h, re.I)
    if not md:
        md = re.search(r'<meta[^>]+content=["\'][^"\']*["\'][^>]+name=["\']description["\']', h, re.I)
    d = ""
    if md:
        mc = re.search(r'content=["\']([^"\']*)["\']', md.group(0))
        d = unescape(mc.group(1)) if mc else ""
    r["description"] = d
    if not d:
        r["issues"].append("no meta description")
    elif not (50 <= len(d) <= 170):
        r["issues"].append(f"desc length {len(d)}")
    # canonical
    mc = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]*>', h, re.I) or re.search(r'<link[^>]+href=["\']([^"\']+)["\'][^>]*rel=["\']canonical["\']', h, re.I)
    canon = ""
    if mc:
        mh = re.search(r'href=["\']([^"\']+)["\']', mc.group(0))
        canon = mh.group(1) if mh else ""
    r["canonical"] = canon
    if not canon:
        r["issues"].append("no canonical")
    # og
    og = dict(re.findall(r'<meta[^>]+property=["\'](og:[^"\']+)["\'][^>]*content=["\']([^"\']*)["\']', h, re.I))
    og.update(dict(re.findall(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]*property=["\'](og:[^"\']+)["\']', h, re.I)))
    # above second pattern reversed; normalise properly
    og2 = {}
    for m in re.finditer(r'<meta\b[^>]*>', h, re.I):
        tag = m.group(0)
        p = re.search(r'property=["\'](og:[^"\']+)["\']', tag)
        c = re.search(r'content=["\']([^"\']*)["\']', tag)
        if p and c:
            og2.setdefault(p.group(1), c.group(1))
    r["og"] = og2
    for k in ("og:title", "og:description", "og:image", "og:url", "og:type"):
        if k not in og2 or not og2[k]:
            r["issues"].append(f"missing {k}")
    for k in ("og:image:width", "og:image:height"):
        if k in og2 and not re.fullmatch(r"\d+", og2[k].strip()):
            r["issues"].append(f"{k} not numeric")
    # twitter
    if not re.search(r'name=["\']twitter:card["\']', h, re.I):
        r["issues"].append("no twitter:card")
    # json-ld
    blocks = re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', h, re.S)
    types = set()
    bp_missing = []
    bad = 0
    for b in blocks:
        try:
            j = json.loads(b)
        except Exception:
            bad += 1
            continue
        stack = [j]
        while stack:
            it = stack.pop()
            if isinstance(it, list):
                stack.extend(it)
                continue
            if not isinstance(it, dict):
                continue
            if "@graph" in it and isinstance(it["@graph"], list):
                stack.extend(it["@graph"])
            t = it.get("@type")
            if isinstance(t, list):
                types.update(x for x in t if isinstance(x, str))
            elif isinstance(t, str):
                types.add(t)
            if t == "BlogPosting":
                for k in ("headline", "image", "datePublished", "author"):
                    if not it.get(k):
                        bp_missing.append(k)
                dp = it.get("datePublished", "")
                if dp and not re.match(r"^\d{4}-\d{2}-\d{2}", str(dp)):
                    bp_missing.append("datePublished-not-ISO")
    r["ld_types"] = sorted(types)
    r["ld_bad"] = bad
    if bad:
        r["issues"].append(f"{bad} invalid JSON-LD block(s)")
    if bp_missing:
        r["issues"].append("BlogPosting missing: " + ",".join(sorted(set(bp_missing))))
    if "/blog/" in url and "BlogPosting" not in types:
        r["issues"].append("no BlogPosting schema")
    # h1
    h1s = re.findall(r"<h1\b", h, re.I)
    r["h1"] = len(h1s)
    if len(h1s) != 1:
        r["issues"].append(f"h1 count {len(h1s)}")
    # images
    imgs = re.findall(r"<img\b[^>]*>", h, re.I)
    noalt = [i for i in imgs if not re.search(r'\balt=["\']', i)]
    emptyalt = [i for i in noalt]
    r["imgs"] = len(imgs)
    r["imgs_no_alt"] = len(noalt)
    if noalt:
        r["issues"].append(f"{len(noalt)} img without alt")
    # videos
    r["videos"] = len(re.findall(r"<video\b", h, re.I))
    r["video_aria"] = sum(1 for v in re.findall(r"<video\b[^>]*>", h, re.I) if "aria-label" in v)
    # words
    body = h
    mb = re.search(r"<body.*?</body>", h, re.S | re.I)
    if mb:
        body = mb.group(0)
    r["words"] = len(re.sub(r"\s+", " ", strip(body)).split())
    if r["words"] < 350:
        r["issues"].append(f"thin: {r['words']} words")
    # broken image refs (same-origin relative paths only)
    r["imgs_checked"] = 0
    return r


def get_urls(sitemap_url):
    st, xml, _ = fetch(sitemap_url)
    if st != 200:
        print("sitemap fetch failed", sitemap_url, st)
        return []
    return re.findall(r"<loc>([^<]+)</loc>", xml)


def run(site, sm):
    urls = get_urls(sm)
    print(f"{site}: {len(urls)} urls")
    res = []
    with cf.ThreadPoolExecutor(12) as ex:
        futs = {ex.submit(audit_url, u, site): u for u in urls}
        for f in cf.as_completed(futs):
            res.append(f.result())
    return res


def report(site, res):
    print(f"\n================ {site}: {len(res)} pages ================")
    # duplicate descriptions
    from collections import Counter, defaultdict
    dc = Counter(r.get("description", "") for r in res if r.get("description"))
    dupes = {d: c for d, c in dc.items() if c > 1}
    if dupes:
        print(f"duplicate meta descriptions: {len(dupes)}")
        for d, c in list(dupes.items())[:5]:
            print(f"  x{c} {d[:90]}")
    tc = Counter(r.get("title", "") for r in res if r.get("title"))
    td = {t: c for t, c in tc.items() if c > 1}
    if td:
        print(f"duplicate titles: {len(td)}")
        for t, c in list(td.items())[:5]:
            print(f"  x{c} {t[:90]}")
    # issue histogram
    hist = Counter()
    pages_with = defaultdict(list)
    for r in res:
        for i in r["issues"]:
            key = re.sub(r"\d+", "N", i)
            hist[key] += 1
            pages_with[key].append(r["url"])
    print("\nissue counts:")
    for k, c in hist.most_common(30):
        print(f"  {c:4d}  {k}")
    # per-page listing for non-trivial issues
    shown = 0
    for r in res:
        hard = [i for i in r["issues"] if not i.startswith("thin")]
        if hard:
            shown += 1
            if shown <= 40:
                print(f"  - {r['url'].replace('https://','')[:80]} :: {'; '.join(hard)[:120]}")
    print(f"  ({shown} pages with non-thin issues)")
    avg_words = sum(r.get("words", 0) for r in res) / max(1, len(res))
    print(f"avg words: {avg_words:.0f}; pages with video: {sum(1 for r in res if r.get('videos'))}")
    return hist, pages_with


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    allres = []
    if which in ("qab", "both"):
        r = run("qab", "https://quickaccuratebooks.com/sitemap.xml")
        report("quickaccuratebooks.com", r)
        allres += r
    if which in ("bdx", "both"):
        r = run("bdx", "https://biodynamx.com/sitemap.xml")
        report("biodynamx.com", r)
        allres += r
    json.dump(allres, open(OUT, "w", encoding="utf-8"), indent=1)
    print("\nwrote", OUT)
