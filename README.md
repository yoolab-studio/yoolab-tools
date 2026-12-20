# YooLab Tools

Free, no-sign-up browser tools for freelancers from YooLab Studio.

- `/` — Free tools hub
- `/get-paid/` — Partial Payment Calculator & Invoice Reminder
- `/late-fee/` — Late Fee & Due Date Calculator
- `/tax-calculator/` — Freelance Tax & Take-Home Pay Calculator (USD)
- `/hourly-rate/` — Hourly Rate & Project Quote Calculator
- `/sitemap.xml`, `/robots.txt` — Search engine index files
- `/cta-track.js` — Local CTA click separation tracker (see below)

Everything runs client-side; no data is uploaded. Tools link to the paid Freelance Income & Expense Tax Tracker on Gumroad.

Published with GitHub Pages from the `main` branch.

## Meta / social tags (prepared for sharing and Search Console)

Every page (`/` and the four tools) carries: `<title>`, `<meta name="description">`, `<link rel="canonical">`, `og:type`, `og:site_name`, `og:title`, `og:description`, `og:url` and `twitter:card=summary`.

- Canonical / `og:url` use the exact live URL, directory form with a trailing slash (`…/yoolab-tools/get-paid/`), matching the `sitemap.xml` entries.
- `og:title` matches `<title>`; `og:description` is a concise English summary of what the tool calculates.
- No OG/Twitter image is committed, so `twitter:card` is `summary` and no `og:image` is declared (never point it at a missing file).
- External product links keep `rel="noopener"` (no `noreferrer`, no `no-referrer`).

## CTA click separation — what works now (client-side only)

Every Gumroad CTA carries `data-cta-tool`, `data-cta-placement` and `data-cta-campaign`, and its URL has a matching `utm_content` so clicks are separated per slot both on the site and on Gumroad.

| Page | `data-cta-tool` | `data-cta-placement` | `utm_campaign` | `utm_content` |
|---|---|---|---|---|
| `/` tracker link | `hub` | `footer_tracker` | `hub_tracker` | `footer_tracker` |
| `/` bundle link | `hub` | `footer_bundle` | `hub_bundle` | `footer_bundle` |
| `/get-paid/` | `get-paid` | `result` | `get_paid_tool` | `result` |
| `/late-fee/` | `late-fee` | `result` | `late_fee_tool` | `result` |
| `/tax-calculator/` | `tax-calculator` | `result` | `tax_calc_tool` | `result` |
| `/hourly-rate/` | `hourly-rate` | `result` | `hourly_rate_tool` | `result` |

`utm_source=webtool` and `utm_medium=referral` stay unchanged.

`cta-track.js` (plain vanilla JS, loaded locally by every page with `defer`) listens for clicks in the capture phase and, when a CTA link is clicked:

1. dispatches a `yoolab_cta_click` `CustomEvent` on `document` with `detail = { event, cta_tool, cta_placement, cta_campaign, link_url, page_path, ts }`;
2. pushes a GA4-style `yoolab_cta_click` object to `window.dataLayer` **if** that array already exists;
3. increments a per-slot counter in `localStorage` under `yoolab_cta_counts_v1` (key format `tool:placement`).

It is wrapped in `try/catch`, makes no network requests, sets no cookies, collects no PII, and never calls `preventDefault()` or changes `rel="noopener"` / `target` — navigation is never blocked.

Check the local counters in a browser console:

```js
JSON.parse(localStorage.getItem('yoolab_cta_counts_v1') || '{}')
// e.g. {"get-paid:result": 3, "hub:footer_tracker": 1}
```

### What is local only vs. what needs GA4/GSC later

- **Works now, purely client-side:** `yoolab_cta_click` CustomEvent, `localStorage` counters, and the `utm_content` value that travels to Gumroad with the click. Counters are per-browser and disappear if the visitor clears site data; they are not aggregated anywhere.
- **Needs GA4 / GTM configured later:** no analytics tag or key is installed in this repository today. Once a GA4 measurement ID (via gtag) or GTM container is added, the existing `window.dataLayer` push can be wired as a `yoolab_cta_click` event trigger — no further change to the pages is needed.
- **Google Search Console:** GSC reports search impressions/clicks and indexing for the sitemap URLs; it does **not** receive CTA clicks. There is no server-side or Gumroad-side click tracking in this repo, and none is claimed.

## Sitemap / robots (GSC readiness)

- `sitemap.xml` lists all five live HTTPS URLs (hub + four tools) with `lastmod` `2026-12-20`, no trailing-slash mismatch against canonical URLs, and no extra parameters.
- `robots.txt` allows all crawling (`User-agent: *` / `Allow: /`) and points to `Sitemap: https://yoolab-studio.github.io/yoolab-tools/sitemap.xml`.
- `.nojekyll` keeps GitHub Pages from re-processing the files.
