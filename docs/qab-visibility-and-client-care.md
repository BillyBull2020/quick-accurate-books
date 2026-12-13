# Quick Accurate Books — visibility and client care, after the 2026-12-12 cleanup

Same treatment as BioDynamX, but the diagnosis turned out different. BioDynamX
needed third-party corroboration. QAB's problem was its own publishing machine.

---

## What the audit found

Measured on the live site and the repo, 2026-12-12:

| Check | Before | Now |
|---|---|---|
| Indexable pages | 66 | 62 |
| Pages with no meta description | 53 | 0 |
| Titles longer than a SERP line | 52 | 0 |
| Near-duplicate page pairs (jaccard > 0.35) | 71 | 0 exact dupes left |
| Pages under 400 words | 30 | 26 |
| Pages with 9 `<h1>` tags | 1 | 0 |
| ai.txt | 404 | live |
| IndexNow | manual | on every deploy |
| Daily auto-content job | running | disabled |

**The root cause.** A GitHub Actions job (`autopilot.yml`, "Ironclaw Daily SEO &
Social Autopilot") ran every day at 05:30 Denver time, generated a post with
Gemini, committed it, and deployed. It produced 60+ posts from a fixed template:
`The <vertical>'s <topic> …` with the vertical swapped between franchises, farmers,
auto shops, construction, manufacturing, trucking, retail, law firms, nonprofits
and startups. Five of them were the same article at 0.93 similarity. That is
Google's scaled-content-abuse pattern, and it suppresses the whole domain — which
is exactly what the visibility probes have been showing: branded #1, money pages
never surfacing for unbranded queries.

Publishing volume was never the bottleneck. A bookkeeper with 12 clients does not
need 66 blog posts; it needs to be the obvious answer for "bookkeeper Thornton"
and to have reviews behind that answer. The generator is now manual-only, with a
comment explaining why.

## What changed (all live and verified)

1. **Content consolidated, not just deleted.** 21 thin or duplicate pages removed,
   every one 301'd to a stronger page — both the clean URL and the `.html` form.
   Verified live: `/tax-season-stress-free-guide` → `/proactive-bookkeeping-profit-tax-savings-small-business-thornton`,
   status 301, and no surviving page links to a removed one.
2. **Every page now has a unique meta description.** 53 were empty, so Google was
   inventing snippets. Each is derived from that page's own first paragraph —
   nothing invented — and deduplicated so no two pages ship the same text.
3. **Titles fit the search result.** 52 titles overflowed and had their brand
   suffix truncated anyway; the suffix is now dropped first so the useful half shows.
4. **ai.txt added** — plain facts for answer engines: entity, credentials (Intuit
   Certified ProAdvisor), service area, how pricing works, and an explicit "this is
   not a CPA firm and does not file returns", which is the misattribution that would
   otherwise get quoted back at a prospect.
5. **IndexNow automated** (`scripts/indexnow_submit.py`, wired into the deploy
   job). Submitting all 62 URLs: Bing 200, Yandex 202, Seznam 200, hub 200.
6. **The six money pages are committed.** They were live but untracked in git —
   one bad deploy or a cleanup of the working tree and they were gone.

## What still needs doing, in order

**1. Reviews. This is the entire game for a local bookkeeper.**
QAB has ONE review at 5.0. The local pack is decided by proximity + reviews +
category, and "bookkeeper near me" is where the calls come from. Twelve reviews
changes the business; another blog post does not.

Text (send by text message, not email):

> Hi {first} — quick favor, 40 seconds. We're trying to get our Google listing
> healthy and reviews are the whole thing. Would you mind saying one honest
> sentence about working with Tanya? {g.page link} — thank you.

Ask every current client, every past client, and the two or three people who
referred someone. Never offer anything in exchange — that violates Google policy
and can get the listing suspended.

**2. The ProAdvisor directory listing.** Tanya is Intuit Certified; the
"Find a ProAdvisor" directory is a high-authority citation *and* a lead source
where people search with buying intent. If she is not listed there, that is the
single cheapest lead channel available.

**3. Local citation set for bookkeeping** (same NAP on every one — name, phone
303-803-8597, tanya@quickaccuratebooks.com, Thornton CO):
Bing Places, Apple Business Connect, BBB Denver, Yelp, Alignable, Nextdoor
business page, Expertise.com, Thumbtack, the Thornton Chamber of Commerce,
Denver Business Journal directory. Chamber membership is worth the fee on
referrals alone for a bookkeeper.

**4. Then, and only then, content.** One page per real client question, written by
someone who did the work — "what my CPA actually needs from me", "QBO vs
bookkeeper", "why my books are always behind". A generator cannot write those,
which is precisely why they rank.

## Client care — what a bookkeeping client needs in week one

The failure mode in bookkeeping is not a bad first impression, it is a slow one:
no engagement letter, unclear document list, and a first month-end that arrives
before anyone agreed what "done" means.

**Hour 0 — confirmation.** What they bought, the flat monthly fee in writing, the
date of their first close, and the one-page document list. Promise: no surprise
invoice, ever — that is already the pricing page's promise, so the onboarding
email must repeat it.

**Day 1 — the four inputs.** QBO accountant-invite accepted, bank/credit card
read-only connections, payroll provider login if applicable, and the last filed
return or prior accountant's trial balance. Nothing else. A long document list is
how onboardings die.

**Day 3 — catch-up scoped.** If the file is behind, scope it in writing with a
fixed price and a delivery date before any work starts. This is where bookkeeping
engagements go bad: open-ended cleanup that the client thinks is included.

**First close — the report that earns the retainer.** Four lines, same day each
month: cash position, what changed, anything that looks wrong, one thing they
should do. Not a P&L dump. The client is buying judgment, not statements.

**Day 30 — the review ask**, plus a question: "what else is eating your time?"
The answer is the next service to sell.

**Standing rule:** if a deadline will be missed, tell them before they notice. In
this business, silence is the only unforgivable failure.
