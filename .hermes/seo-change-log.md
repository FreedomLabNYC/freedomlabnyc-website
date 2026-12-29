# Freedom Lab SEO / Analytics Change Log

Running reference for Wren. Keep entries concise; include what changed, why, and verification.

## 2026-12-29 — Open-weight AI distribution
- Added a public comparison, scoped agent reference and Resources card. Check the compiled article, breadcrumb data, sitemap and Markdown link together.

## 2026-12-12 — Membership funnel coverage
- Build fills missing GA4 tags and adds new public directory pages to the deployed sitemap. Join and the application form are measured but remain noindex; confirmation is not a conversion.
- Separate tier clicks, form starts, acknowledged applications, checkout attempts, valid Stripe handoffs and failures. No form answers, payment URLs or session IDs in custom funnel events.
- Run scripts/test_analytics.py after the build and scripts/qa_membership.py for Chromium coverage. Stripe and the paid ledger, not GA4, establish payment.

## 2026-05-25 — GA4/GSC + sitewide analytics
- Verified GA4/GSC connector: GSC `https://freedomlab.nyc/`, GA4 property `538027221`.
- Verified primary conversion/key event: `join_waitlist_submit` (`properties/538027221/conversionEvents/14945303707`).
- Added/verified conversion fires only after successful `/join/` waitlist submit.
- Added sitewide analytics for Luma, donate, contact, join, and outbound clicks via `js/analytics-events.js` / footer loading.
- Added UTMs to Luma/social outbound links.

## 2026-05-25 — Low-lift search snippet metadata
- Updated metadata only for `/classes-events/`: title/meta/social descriptions target Bitcoin, privacy, self-hosting, open-source AI, freedom tech events in NYC.
- Updated metadata only for `/contact/`: title/meta/social descriptions target visit/contact/collaborate/NYC freedom tech space intent.
- Updated metadata only for `/resources/`: title/meta/social descriptions target Bitcoin, privacy, self-hosting guides.
- No visible page body copy or design changed in this metadata pass.

## 2026-05-25 — Technical SEO cleanup
- Shortened overlong meta descriptions on homepage and resource pages so snippets are less likely to truncate.
- Added missing canonical tags to `/onion/`, `/thankyou/`, and `/poll/`.
- Re-ran generated SEO metadata/sitemap after fixes.

## 2026-05-26 — Event pages, resource schema, media accessibility protocol
- Added durable /events/<date-title>/ pages generated from Luma events JSON; Luma remains RSVP/ticketing CTA/source of truth.
- Added media accessibility audit for alt text, lazy loading, and video labels/captions.
- Extended SEO generator to enrich resource TechArticle schema with audience/time/prerequisites/outcomes when present.
- Generated 26 event pages and updated sitemap to include 72 URLs.
## 2026-05-29 — SEO stewardship pilot baseline

- Ran initial autonomy-gradient SEO/website-health baseline for Freedom Lab.
- GSC monitor: 72 sitemap URLs inspected from cached/current Search Console data; sitemap submitted, not pending, last downloaded 2026-05-28; no actionable canonical/robots/duplicate/blocking errors found. Most unindexed URLs are waiting on Google (Discovered/Unknown/Crawled currently not indexed).
- Technical audits: `scripts/audit-media-accessibility.py` passed; JSON-LD parse check passed across HTML pages.
- Green fix: aligned generated event-page OG/Twitter preview images with the site-wide rectangular Freedom Lab signature preview required by `scripts/audit-shared-styles.py`, while preserving per-event cover images in visible page content and Event JSON-LD.
- Verification: patched 26 event pages narrowly for preview metadata; `python3 scripts/audit-shared-styles.py` passed; `python3 scripts/audit-media-accessibility.py` passed; JSON-LD parse failures: 0.
- Note: `python3 scripts/apply-seo.py` currently mutates some resource JSON-LD incorrectly; reverted those generated changes and left script repair as a follow-up before using it in automated stewardship.
## 2026-05-29 — Agent-readable public index

- Expanded root `llms.txt` from a simple resource list into a public agent-readable index for Freedom Lab.
- Added canonical facts, public/private boundary notes, agent interaction policy, public data feeds, task-organized learning paths, and downloadable `.skill` links where available.
- Purpose: help AI assistants route users to accurate public Freedom Lab events/resources without inventing venue, membership, RSVP, or internal details.
- Verification: root `llms.txt` fetchable locally; publish/live verification recorded with the related commit.
## 2026-05-29 — Public agent response guide

- Added `/agent-guide/` as a public canonical response/routing guide for AI assistants.
- Linked it from `llms.txt` and added it to `sitemap.xml`.
- The guide defines one-sentence/one-paragraph descriptions, routing for common user intents, claims agents should not make, citation preferences, and machine-readable public links.
- Verification: shared style/media audits, JSON-LD parse check, deploy, and live no-cache fetch.
## 2026-05-30 — Freedom tech in NYC AI-search landing page

- Added `/freedom-tech-nyc/` as a dedicated public answer page for users/agents asking where to go in NYC for freedom tech.
- Linked it from the homepage, `agent-guide`, `llms.txt`, and `sitemap.xml`.
- Goal: make Freedom Lab NYC easier for AI/search systems to include for queries about Bitcoin, Nostr, privacy, open-source AI, self-hosting, mesh/decentralized infrastructure, and hacker/community spaces in NYC.

## 2026-07-20 — GSC monitor freshness repair

- Fixed `~/.hermes/scripts/freedom_lab_gsc_monitor.py` so successful URL Inspection results refresh after seven days instead of being cached permanently; the bounded loop now rotates through the least-recently checked URLs first.
- Two verification runs refreshed 20 of 77 sitemap URLs without API errors and advanced to a second batch, proving the rotation works. The current mixed fresh/cached indexed count rose from 5 to 18 as 13 previously stale statuses were updated.
- Search Console reports the sitemap as submitted, not pending, and last downloaded on 2026-07-18; no actionable canonical, robots, duplicate, 404, or server issues were found.
- Local shared-style/media audits passed, and all 153 JSON-LD blocks across 83 HTML files parsed successfully.

## 2026-08-03 — Join experiment duplicate-canonical cleanup

- Search Console identified `/join2/` as a duplicate of the indexed primary `/join/` page and selected `/join/` as Google's canonical.
- Aligned `/join2/` canonical, Open Graph URL, and WebPage JSON-LD with `/join/`; marked the experimental route `noindex, follow`; removed it from the sitemap; and excluded it from future generated sitemaps.
- No visible page copy or design changed.

## 2026-08-17 — Resource Lab media accessibility and event-archive guardrail

- Added native lazy loading to the Resource Lab slide-deck image so the public page passes the media-accessibility guardrail without changing visible content.
- Retired the duplicate GitHub event-archive workflow after its scheduled run failed branch protection and revealed that it would replace 30 curated archive entries with only 28 Luma API entries. The active additive Hermes watchdog remains enabled and preserves manual entries.
- GSC monitor checked 10 URLs (77 tracked) and found no actionable indexing errors; shared styles and all JSON-LD blocks also passed audit.

## 2026-08-24 — SEO audit guardrails aligned with current public scope

- Updated the shared-style audit to accept matching, self-hosted event-specific preview artwork only on `/events/` pages and only when the referenced local event-archive asset exists; the site-wide rectangular signature image remains required elsewhere.
- Updated the media-accessibility audit to skip explicitly `noindex` design-review/utility pages, matching its public-page scope while retaining checks on indexable pages.
- GSC monitor checked 10 of 77 sitemap URLs: 53 submitted/indexed, 24 waiting on Google, and no actionable canonical, robots, duplicate, 404, or server issues.
- Verification: shared-style and media audits passed; event-preview and public/noindex regression probes passed; 154 JSON-LD blocks across 83 HTML files parsed with zero errors; event-archive image tests passed (9/9).

## 2026-11-09 — Agentic Payments deck media accessibility

- Marked decorative skyline images as hidden from assistive technology and added explicit loading behavior to slide/QR imagery.
- Added accessible labels to four silent video animations and a shared WebVTT captions track documenting that they contain no audio.
- Verified all four MP4s are video-only with `ffprobe`; no spoken-audio transcript was omitted.

## 2026-11-09 — GSC live sitemap monitor repair

- Updated `~/.hermes/scripts/freedom_lab_gsc_monitor.py` to inspect the deployed sitemap with a bounded no-cache fetch and a visible local fallback instead of silently using a stale checkout.
- Live monitoring now covers 84 URLs rather than the stale local list of 78; all six previously omitted resource URLs returned fresh `PASS / Submitted and indexed` inspections.
- Current totals: 71 submitted/indexed, 13 waiting on Google, and no actionable indexing errors.
