"""Consolidate QAB's exact-duplicate posts.

Four pages are the same article at jaccard 0.92-0.94 with
proactive-bookkeeping-profit-tax-savings-small-business-thornton.html (the
survivor): near-identical text, different titles. Google treats that as scaled
content abuse, and it dilutes the page that should be ranking.

This deletes the four, 301s both URL forms to the survivor, and removes every
reference (blog.html card, sitemap.xml, ai-sitemap.xml). Idempotent: re-running
after a partial failure is safe.
"""
import json
import os
import re

Q = os.path.dirname(os.path.abspath(__file__))
os.chdir(Q)

SURVIVOR = "proactive-bookkeeping-profit-tax-savings-small-business-thornton"
DROPS = [
    "beyond-balance-sheet-hidden-growth-opportunities-proactive-bookkeeping-thornton-co",
    "strategic-bookkeeping-small-business-growth-investment-thornton",
    "tax-season-stress-free-guide",
    "unlocking-hidden-profits-thornton-small-business-bookkeeping",
]

# 1. firebase.json redirects
fire = json.load(open("firebase.json", encoding="utf-8"))
redirects = fire["hosting"]["redirects"]
existing = {r["source"] for r in redirects}
added = 0
for slug in DROPS:
    for src in (f"/{slug}", f"/{slug}.html"):
        if src not in existing:
            redirects.insert(0, {"source": src, "destination": f"/{SURVIVOR}", "type": 301})
            added += 1
json.dump(fire, open("firebase.json", "w", encoding="utf-8"), indent=2)
print(f"firebase.json: +{added} redirects -> /{SURVIVOR}")

# 2. delete the files
for slug in DROPS:
    p = f"{slug}.html"
    if os.path.exists(p):
        os.remove(p)
        print("deleted", p)

# 3. strip references from blog.html and the sitemaps
for name in ("blog.html", "sitemap.xml", "ai-sitemap.xml"):
    if not os.path.exists(name):
        continue
    txt = open(name, encoding="utf-8", errors="ignore").read()
    before = txt
    for slug in DROPS:
        if name == "blog.html":
            # remove the whole card block that links to this slug
            txt = re.sub(
                r'(?is)<article[^>]*>(?:(?!</article>).)*?' + re.escape(slug) + r'(?:(?!</article>).)*?</article>\s*',
                "", txt)
            txt = re.sub(
                r'(?is)<div[^>]*class="[^"]*(?:card|post)[^"]*"[^>]*>(?:(?!</div>\s*(?:<div[^>]*class="[^"]*(?:card|post)|$)).)*?'
                + re.escape(slug) + r'(?:(?!</div>).)*?</div>\s*', "", txt)
        # drop any sitemap/url entry mentioning the slug
        txt = re.sub(r"(?is)<url>(?:(?!</url>).)*?" + re.escape(slug) + r"(?:(?!</url>).)*?</url>", "", txt)
        txt = re.sub(r"(?is)<li[^>]*>(?:(?!</li>).)*?" + re.escape(slug) + r"(?:(?!</li>).)*?</li>", "", txt)
    if txt != before:
        open(name, "w", encoding="utf-8").write(txt)
    left = txt.count(DROPS[0]) if False else sum(txt.count(s) for s in DROPS)
    print(f"{name}: remaining references = {left}")

# 4. report
print("\nsitemap urls now:", len(re.findall(r"<loc>", open("sitemap.xml", encoding="utf-8").read())))
