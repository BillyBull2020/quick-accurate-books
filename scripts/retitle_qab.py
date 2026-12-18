#!/usr/bin/env python3
"""Hand-tuned SERP-length (<62 char) titles for QAB pages whose <title> was overflowing.

Applies each mapping to <title>, og:title, twitter:title and the <h1> when the h1 text
matches the old title (minus brand suffix).
"""
import glob, html, io, os, re

QAB = r"C:/Users/billy/quick-accurate-books/"

NEW = {
 "beyond-balance-sheet-strategic-small-business-growth": "Beyond the Balance Sheet: Bookkeeping for Business Growth",
 "bookkeeping-in-thornton-co-what-local-franchises-owners-should-expect": "Bookkeeping in Thornton, CO: What Franchise Owners Expect",
 "bookkeeping-red-flags-small-business-survival-growth": "The Bookkeeping Red Flags You Can't Afford to Ignore",
 "cash-basis-vs-accrual-accounting": "Cash vs. Accrual Accounting: Which Is Right for You?",
 "cash-flow-mastery-7-deadly-mistakes-thornton-small-business": "7 Deadly Cash Flow Mistakes Small Businesses Make",
 "financial-forecasting-for-franchises-plan-12-months-ahead-with-confidence": "Financial Forecasting for Franchises: Plan 12 Months Ahead",
 "forecasting-for-profit-proactive-bookkeeping-strategies-thornton-colorado": "Forecasting for Profit: Bookkeeping for Colorado Owners",
 "hidden-costs-of-diy-bookkeeping": "The Hidden Costs of DIY Bookkeeping for Founders",
 "how-consulting-owners-get-their-books-closed-by-the-10th-every-month": "How Consulting Owners Close Their Books by the 10th",
 "how-manufacturing-owners-can-see-financial-problems-90-days-before-they-happen": "Manufacturing: Spot Financial Problems 90 Days Early",
 "how-professional-bookkeeping-saves-non-profits-owners-15-hours-per-month": "Bookkeeping Saves Nonprofits Owners 15 Hours a Month",
 "how-quickbooks-certification-protects-your-business": "Why an Intuit Certified ProAdvisor Matters",
 "how-to-improve-accounts-receivable": "Stop Chasing Payments: Fix Accounts Receivable",
 "how-to-make-your-construction-companies-business-the-number-1-answer-in-thornton-co": "How Construction Companies Win the #1 Answer in Thornton",
 "importance-of-daily-bookkeeping-small-business": "Why Daily Bookkeeping Is the Secret to Small Business Growth",
 "ive-reconciled-1000+-months-of-farmers-books-heres-what-every-owner-gets-wrong": "1,000+ Months of Farmers' Books: What Owners Get Wrong",
 "ive-reconciled-1000+-months-of-startups-books-heres-what-every-owner-gets-wrong": "1,000+ Months of Startup Books: What Owners Get Wrong",
 "ive-reconciled-1000-months-of-law-firms-books-heres-what-every-owner-gets-wrong": "1,000+ Months of Law Firm Books: What Owners Get Wrong",
 "local-seo-for-retail-stores-dominate-thornton-co-search-results-in-2026": "Local SEO for Retail Stores in Thornton, CO (2026)",
 "payroll-mistakes-that-cost-startups-businesses-money": "Payroll Mistakes That Cost Startup Businesses Money",
 "proactive-bookkeeping-profit-tax-savings-small-business-thornton": "Beyond Compliance: Bookkeeping That Cuts Your Tax Bill",
 "proactive-bookkeeping-strategies-thornton-small-businesses": "Bookkeeping Strategies for Thornton Small Businesses",
 "proactive-bookkeeping-sustainable-growth-small-business": "Proactive Bookkeeping for Sustainable Small Business Growth",
 "remote-bookkeeping-benefits": "5 Reasons Remote Bookkeeping Is the Future",
 "restaurant-owners-cash-flow-survival-guide-5-numbers-weekly": "Restaurant Cash Flow: 5 Numbers to Track Weekly",
 "the-13-week-cash-flow-forecast-that-could-save-your-trucking-companies-business": "The 13-Week Cash Flow Forecast for Trucking Companies",
 "the-construction-companies-tax-deductions-your-cpa-is-missing-because-they-dont-": "Construction Tax Deductions Your CPA Is Missing",
 "the-construction-companies-tax-preparation-guide-everything-you-need-for-2026": "Construction Company Tax Prep Guide for 2026",
 "the-franchises-bookkeeping-checklist-7-things-youre-probably-doing-wrong": "Franchise Bookkeeping Checklist: 7 Costly Mistakes",
 "the-law-firms-bookkeeping-checklist-7-things-youre-probably-doing-wrong": "Law Firm Bookkeeping Checklist: 7 Costly Mistakes",
 "the-retail-stores-tax-deductions-your-cpa-is-missing-because-they-dont-see-your-": "Retail Tax Deductions Your CPA Is Missing",
 "thornton-business-bookkeeping-audit-001": "Thornton Revenue Leak Audit: Stop Losing Profit",
 "thornton-law-firm-profit-audit": "Bookkeeping for Law Firms: Where the Money Goes Quiet",
 "why-auto-shops-businesses-in-thornton-co-need-a-bookkeeper-not-just-a-cpa": "Why Auto Shops Need a Bookkeeper (Not Just a CPA)",
 "why-farmers-businesses-in-thornton-co-need-a-bookkeeper-not-just-a-cpa": "Why Farmers Need a Bookkeeper, Not Just a CPA",
 "why-franchises-owners-who-do-their-own-books-are-losing-14000-per-year": "Franchise Owners on DIY Books Lose $14,000 a Year",
 "why-non-profits-businesses-dont-fail-from-low-revenue-\u2014-they-fail-from-cash-flow": "Why Nonprofits Fail: It's Cash Flow, Not Revenue",
}

changed = 0
for f in sorted(glob.glob(QAB + "*.html")):
    slug = os.path.basename(f)[:-5]
    new = NEW.get(slug)
    if not new:
        continue
    h = io.open(f, encoding="utf-8", errors="ignore").read()
    orig = h
    old_t = re.search(r"<title>(.*?)</title>", h, re.S)
    old_title = html.unescape(old_t.group(1)).strip() if old_t else ""
    h = re.sub(r"<title>.*?</title>", "<title>" + html.escape(new, quote=False) + "</title>", h, count=1, flags=re.S)

    # og:title / twitter:title
    for attr, key in (("property", "og:title"), ("name", "twitter:title")):
        pat = re.compile(r'(<meta[^>]*' + attr + r'=["\']' + key + r'["\'][^>]*content=["\'])([^"\']*)(")')
        h = pat.sub(lambda m: m.group(1) + html.escape(new, quote=False) + m.group(3), h)

    # h1: replace the text inside the first <h1> if it matches the old headline (sans brand)
    clean_old = re.sub(r"\s*\|\s*(Quick Accurate Books|Bookkeeping Insights)\s*$", "", old_title).strip()
    m = re.search(r"(<h1[^>]*>)(.*?)(</h1>)", h, re.S)
    if m:
        inner = html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
        if inner and (inner == clean_old or inner == old_title or len(inner) > 60):
            h = h[:m.start(2)] + html.escape(new, quote=False) + h[m.end(2):]

    if h != orig:
        io.open(f, "w", encoding="utf-8", newline="\n").write(h)
        changed += 1
        print(f"{len(new):2d}  {slug[:55]:57s} -> {new}")

print("changed:", changed, "of", len(NEW))
for k, v in NEW.items():
    if len(v) > 62:
        print("TOO LONG:", len(v), k)
