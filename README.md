# YooLab Tools

Free, no-sign-up browser tools for freelancers from YooLab Studio.

- `/` — Free tools hub
- `/tools/freelance/get-paid/` — Partial Payment Calculator & Invoice Reminder
- `/tools/freelance/late-fee/` — Late Fee & Due Date Calculator
- `/tools/freelance/tax-calculator/` — Freelance Tax & Take-Home Pay Calculator (USD)
- `/tools/freelance/hourly-rate/` — Hourly Rate & Project Quote Calculator
- `/tools/freelance/1099-checker/` — 1099-NEC Checker for 2026 payments (US federal, $2,000 threshold)
- `/tools/freelance/safe-harbor/` — 2026 Estimated Tax Safe Harbor Calculator (90% / 100% / 110% tests, Jan 15, 2027 deadline)
- `/tools/freelance/1099-k-reconciler/` — 1099-K vs Bank Deposits Reconciler (Box 1a gross payments vs bank deposits, fees, refunds, year-end payouts)
- `/tools/freelance/mileage-deduction/` — 2026 IRS Split Mileage Deduction Calculator (72.5¢ Jan–Jun / 76¢ Jul–Dec, Schedule C)
- `/faq/` — 2027 Q1 Freelancer Tax & Late Fee FAQ (5 questions, FAQPage JSON-LD, links to the tools)
- `/sitemap.xml`, `/robots.txt` — Search engine index files
- `/og-yoolab-tools.png` — 1200×630 OG/Twitter share image used by all ten pages
- `/cta-track.js` — Local CTA click separation tracker (see below)

Everything runs client-side; no data is uploaded. Tools link to the paid Freelance Income & Expense Tax Tracker on Gumroad.

## Canonical product prices (confirmed 2026-12-22)

| Product | Price |
|---|---|
| 1호 `2027 Minimal Planner` | `$7.99` |
| 2호 `Freelance Income, Expense & Tax Set-Aside Tracker` | `$12` (`FIRST10` first 10 buyers: `$6.99`, applied automatically via `/l/hbizts/FIRST10`) |
| 3호 `2027 Freelancer Kit` (bundle) | `$16` |

All site CTAs point to `/l/hbizts/FIRST10?...` so the `$6.99` FIRST10 price applies automatically. No other price or discount code appears on these pages. `tax-calculator`, `1099-checker`, `faq` and `hourly-rate` carry the `.estimate-notice` banner; `late-fee` states the figures are an estimate, not legal advice.

Published with GitHub Pages from the `main` branch.

## Meta / social tags (sharing and Search Console)

Every page (`/`, the eight tools and `/faq/`) carries: `<title>`, `<meta name="description">`, `<meta name="robots" content="index,follow">`, `<link rel="canonical">`, `og:type`, `og:site_name`, `og:title`, `og:description`, `og:url`, `og:image`, `og:image:type`, `og:image:width`, `og:image:height`, `og:image:alt`, and `twitter:card=summary_large_image` with `twitter:title`, `twitter:description`, `twitter:image`.

- Titles and descriptions are written as problem-sentence English long-tail search phrases (e.g. “Client Didn't Pay on Time? Calculate Overdue Invoice Late Fees | YooLab”); no keyword stuffing.
- Canonical / `og:url` use the exact live URL, directory form with a trailing slash (`https://yoolabstudio.com/tools/freelance/get-paid/`), matching the `sitemap.xml` entries.
- `<title>` = `og:title` = `twitter:title`; `<meta name="description">` = `og:description` = `twitter:description`.
- The share image is `https://yoolabstudio.com/og-yoolab-tools.png` (1200×630 PNG, 143,313 B, sha256 `5a470ea3d744ca7a…`), declared in `og:image`, `og:image:width/height/alt` and `twitter:image` on all ten pages.
- External product links keep `rel="noopener"` (no `noreferrer`, no `no-referrer`).

## Structured data (JSON-LD)

Each page carries its own `<script type="application/ld+json">` block(s), generated from its own `<title>`, `<meta name="description">` and canonical URL so the structured values match the visible/social metadata:

| Page | `@type` | Key fields |
|---|---|---|
| `/` | `CollectionPage` | `url`, `name`, `description`, `mainEntity` = `ItemList` (`numberOfItems: 9`) listing the eight tools and `/faq/` with positions 1–9 |
| `/tools/freelance/get-paid/`, `/tools/freelance/late-fee/`, `/tools/freelance/tax-calculator/`, `/tools/freelance/hourly-rate/`, `/tools/freelance/1099-checker/`, `/tools/freelance/safe-harbor/`, `/tools/freelance/1099-k-reconciler/`, `/tools/freelance/mileage-deduction/` | `WebApplication` | `name` = title, `url` = canonical, `description` = meta description, `applicationCategory: "BusinessApplication"`, `operatingSystem: "Any"`, `isAccessibleForFree: true`, `offers: {"@type": "Offer", "price": "0", "priceCurrency": "USD"}`, `inLanguage: "en-US"`, `publisher` Organization YooLab Studio |
| `/tools/freelance/safe-harbor/`, `/tools/freelance/mileage-deduction/` (also carry `FAQPage`) | `FAQPage` | 6 and 3 `Question` / `acceptedAnswer` pairs (kept from the original tool source) |
| `/faq/` | `FAQPage` | `url`, `name`, 5 `Question` / `acceptedAnswer` pairs |

## CTA click separation — what works now (client-side only)

Every Gumroad CTA carries `data-cta-tool`, `data-cta-placement` and `data-cta-campaign`, and its URL has a matching `utm_content` so clicks are separated per slot both on the site and on Gumroad.

| Page | `data-cta-tool` | `data-cta-placement` | `utm_campaign` | `utm_content` |
|---|---|---|---|---|
| `/` tracker link | `hub` | `footer_tracker` | `hub_tracker` | `footer_tracker` |
| `/` bundle link | `hub` | `footer_bundle` | `hub_bundle` | `footer_bundle` |
| `/tools/freelance/get-paid/` | `get-paid` | `result` | `get_paid_tool` | `result` |
| `/tools/freelance/late-fee/` | `late-fee` | `result` | `late_fee_tool` | `result` |
| `/tools/freelance/tax-calculator/` | `tax-calculator` | `result` | `tax_calc_tool` | `result` |
| `/tools/freelance/hourly-rate/` | `hourly-rate` | `result` | `hourly_rate_tool` | `result` |
| `/tools/freelance/1099-checker/` | `1099-checker` | `result` | `1099_checker_tool` | `result` |
| `/tools/freelance/safe-harbor/` | `safe-harbor` | `result` | `safe_harbor_tool` | `result` |
| `/tools/freelance/1099-k-reconciler/` | `1099-k-reconciler` | `result` | `1099_k_reconciler_tool` | `reconciler_footer` |
| `/tools/freelance/mileage-deduction/` | `mileage-deduction` | `result` | `mileage_deduction_tool` | `result` |
| `/faq/` | `faq_2027q1` | `footer` | `faq_2027q1` | `faq_cta` |

`utm_source=webtool` on every CTA; `utm_medium=referral` on the hub and the calculators, `utm_medium=cta` on `/tools/freelance/1099-checker/` and `/faq/`. On `/tools/freelance/1099-k-reconciler/` only, a Pinterest visit with `utm_campaign=1099_k_gap800` (or the legacy `gap800`) keeps `utm_source=pinterest&utm_medium=pin&utm_campaign=1099_k_gap800` on the CTA instead of falling back to the tool campaign; `?qa=1` no longer hides that CTA and its clicks are separated by `cta-track.js` (`is_qa: true`, `yoolab_cta_qa_counts_v1`). Every Gumroad CTA is a real `href` in the static HTML (with `target="_blank" rel="noopener"`), so the buttons work even before any script runs; the page scripts only re-validate the URL and unhide elements.

`cta-track.js` (plain vanilla JS, loaded locally by every page with `defer`) listens for clicks in the capture phase and, when a CTA link is clicked:

1. dispatches a `yoolab_cta_click` `CustomEvent` on `document` with `detail = { event, cta_tool, cta_placement, cta_campaign, link_url, page_path, is_qa, ts }`;
2. pushes a GA4-style `yoolab_cta_click` object to `window.dataLayer` **if** that array already exists (same fields, including `is_qa`);
3. increments a per-slot counter in `localStorage` under `yoolab_cta_counts_v1` (key format `tool:placement`), or under the separate `yoolab_cta_qa_counts_v1` when the page was opened with `?qa=1` or `?utm_source=qa` (`is_qa: true`). QA clicks never touch the normal `yoolab_cta_counts_v1` totals, and CTA hrefs / UTM parameters are unchanged.

It is wrapped in `try/catch`, makes no network requests, sets no cookies, collects no PII, and never calls `preventDefault()` or changes `rel="noopener"` / `target` — navigation is never blocked.

Check the local counters in a browser console:

```js
JSON.parse(localStorage.getItem('yoolab_cta_counts_v1') || '{}')
// e.g. {"get-paid:result": 3, "hub:footer_tracker": 1}
```

QA clicks are kept apart:

```js
JSON.parse(localStorage.getItem('yoolab_cta_qa_counts_v1') || '{}')
// e.g. {"get-paid:result": 2} — recorded only on pages opened with ?qa=1 or ?utm_source=qa
```

### What is local only vs. what needs GA4/GSC later

- **Works now, purely client-side:** `yoolab_cta_click` CustomEvent, `localStorage` counters, and the `utm_content` value that travels to Gumroad with the click. Counters are per-browser and disappear if the visitor clears site data; they are not aggregated anywhere.
- **Needs GA4 / GTM configured later:** no analytics tag or key is installed in this repository today. Once a GA4 measurement ID (via gtag) or GTM container is added, the existing `window.dataLayer` push can be wired as a `yoolab_cta_click` event trigger — no further change to the pages is needed.
- **Google Search Console:** GSC reports search impressions/clicks and indexing for the sitemap URLs; it does **not** receive CTA clicks. There is no server-side or Gumroad-side click tracking in this repo, and none is claimed.

## Sitemap / robots (GSC readiness)

- `sitemap.xml` lists all ten live HTTPS URLs (hub, eight tools and FAQ) with `lastmod` `2026-12-22` for the hub and the three new tools (`2026-12-21` for the other six), no trailing-slash mismatch against canonical URLs, and no extra parameters.
- `robots.txt` allows all crawling (`User-agent: *` / `Allow: /`) and points to `Sitemap: https://yoolabstudio.com/sitemap.xml`.
- `.nojekyll` keeps GitHub Pages from re-processing the files.
