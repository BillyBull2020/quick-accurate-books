# Quick Accurate Books — audit held for Tanya

**State: nothing in this file has been deployed.** The edits described below exist only in the local
working copy on Billy's machine. Live quickaccuratebooks.com is unchanged.

Created 2027-01-02. Billy's instruction: wait on QAB until Tanya answers the questions.

---

## 1. Live right now, and wrong (not from my edits)

**Fabricated testimonials.** `index.html` publishes three client testimonials with invented people:

- "Sarah Jenkins, Founder, Creative Solutions" — "Tanya completely transformed our financial chaos..."
- "Michael Ross, CEO, TechStart Inc." — "isn't just a vendor, they are a true partner..."
- "Amanda Lewis, Owner, Lewis Consulting" — "the best decision I made this year..."

TechStart is also one of the four fabricated test contacts in the outreach database, so these names
came from the same invented set.

**Fabricated review count.** The homepage JSON-LD (and `llms-full.txt`) carries:

```
aggregateRating: { ratingValue: 5, reviewCount: 50, bestRating: 5, worstRating: 1 }
```

The real Google Business Profile has one review at 5.0. Telling Google it has 50 is a structured-data
policy violation (rich result removal, manual action risk) and, since the FTC rule on fake reviews took
effect, a legal exposure — the same class of claim Billy already removed from biodynamx.com.

**Duplicate page.** `44-point-profit-protocol-thornton-bookkeeping.html` contained a second complete
copy of the article appended after the first (two h1s, two articles, two footers).

**Broken meta description.** `the-retail-store-owners-guide-to-a-clean-month-end-close.html` used
single-quoted attributes around a description containing "Owner's", so the tag terminated early.

**AI sitemap pointed at redirects.** `ai-sitemap.xml` listed 52 URLs ending in `.html`; under
`cleanUrls` every one of them 301s. The AI-facing sitemap was advertising the redirecting form.

## 2. Edited locally, not deployed

| File | Change |
| --- | --- |
| `index.html` | removed the `aggregateRating` block; replaced the three invented testimonials with an honest "no testimonials here yet" section |
| `llms-full.txt` | removed `aggregateRating`; `price: 0` replaced with "quoted in writing per engagement" |
| `ai-sitemap.xml` | stripped `.html` from 52 URLs |
| `44-point-profit-protocol-thornton-bookkeeping.html` | removed the appended duplicate (now 1 h1, 1 article, 1 footer) |
| `the-retail-store-owners-guide-to-a-clean-month-end-close.html` | fixed 4 broken single-quoted meta descriptions |
| `why-non-profits-...-cash-flow.html` | percent-encoded the em dash in the canonical to match the sitemap |

Head hygiene otherwise is clean: 67/67 sitemap URLs return 200, every page has a title, canonical and
share image, no `.html` canonicals, JSON-LD present (AccountingService, FAQPage, OfferCatalog).

## 3. Questions for Tanya

1. **The three testimonials** — are any of them real clients under different names? If not, they come
   down (my local edit already does this) or are replaced with real quotes she has permission to use.
2. **"over 500 structural audits"** on the 44-point post — is that her real number? If it is not
   documented, it should be cut, because it is the kind of figure a prospect can ask her to prove.
3. **Pricing** — the site says one flat monthly fee quoted in writing, but the schema carried
   `price: 0`. Is there a real starting number she is willing to publish, or does it stay "quoted"?
4. **Google profile** — the audit doc says one review at 5.0. Is that still the count, and does she have
   the text and the reviewer's permission to quote it on the site? That is the only honest way to get a
   review on the page.
5. **The blog** — 40+ posts with video heroes are live. Does she want them kept, pruned, or rewritten
   in her voice? Nothing about them is wrong; the question is whether she stands behind the copy.

## 4. Deploy command when it is green-lit

```
cd C:/Users/billy/quick-accurate-books
firebase deploy --only hosting --project quick-accurate-books --non-interactive
```

Firebase CLI is authenticated as expertaisolutions@gmail.com. QAB is a flat static site with
`cleanUrls: true` — every canonical and sitemap entry must be extensionless.
