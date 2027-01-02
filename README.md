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
- `/og-studio.png` — 1200×630 YooLab Studio OG/Twitter share image (v2 2026-12-31, referenced as `og-studio.png?v=2` on 41 pages; four tool pages keep their own card)
- `/cta-track.js` — Local CTA click separation tracker (see below)

Everything runs client-side; no data is uploaded. The paid Freelance Income & Expense Tax Set-Aside Tracker is unpublished as of 2026-12-30, so no page links to it: every toolkit slot is a free waitlist slot that links to the free Kit deadline-reminder form (`10373460`).

## 4R 2027-01-02 — result CTA → Kit email form (5 tax tools) and old short-URL source carry-over (14 stubs)

- **Result CTA now points at the Kit email form on 5 freelance tax tools** (`1099-checker`, `1099-k-reconciler`, `1099-nec-2000`, `safe-harbor`, `underpayment-penalty`): the `#resultCta` link changes from `#yl-next` ("Save this result & see next steps") to `#kit-reminder` (`#kit` on `underpayment-penalty`) with the matching lead-magnet text — `Email me the next tax deadline →` on the two 1099 tools whose Kit box promises deadline reminders, `Get the free deadline one-pager →` on the three whose Kit box delivers the 2027 Estimated Tax Deadline one-pager (PDF). The Kit section gets `style="scroll-margin-top:118px"` so the heading and email field land below the sticky header. Markup-only: calculator JS, Kit form `10373460`, UTM/`data-cta-*` attributes and canonical URLs are unchanged.
- **Old short-URL redirect stubs keep the external source for GoatCounter** (all 14 stubs: `/1099-checker/`, `/1099-k-reconciler/`, `/1099-nec-2000/`, `/get-paid/`, `/hourly-rate/`, `/late-fee/`, `/mileage-deduction/`, `/revision-fee/`, `/safe-harbor/`, `/tax-calculator/`, `/tools/1099-nec-2000/`, `/tools/aca-cliff-63840/`, `/tools/se-health-deduction/`, `/tools/underpayment-penalty/`): the stub stashes its own external `document.referrer` in `sessionStorage` (`yl_ext_ref`, ≤300 chars; cleared when there is none or it is same-site) before redirecting, and the 13 destination pages' inline GoatCounter guard adds a `referrer` callback that reads and removes `yl_ext_ref` once and sends it as `r` only when it is an http(s) URL on another host. Without this, the redirect made the final page's referrer the stub itself (same site) and GoatCounter dropped every external source from the old URLs; UTM query strings were already carried by `location.search` + `location.hash` and stay untouched. The literal `location.replace("<final URL>" + location.search + location.hash)`, `meta http-equiv=refresh`, canonical and noindex stay unchanged.
- Not touched: `sitemap.xml` (46 URLs), the other 33 pages, `sync_site.py`, `qa_check.py`, `play/receipt-dodge/` (v1.5.1). New Meal tools, pins and stock SVG from the 2027-01-02 3-LLM deliverables are **held** (not in this PR).

## 1R 2027-01-02 — `og-receipt-dodge.png` v1.3.2 rebuild and the `/play/` → tax-tool bridge CTA

- **`og-receipt-dodge.png` rebuilt from the real v1.3.2 start screen** (`1200×630`, `110,384 B`, SHA-256 `3352718a6df0fe426b6a936610631416d560acfe9260d359043e9bd7fd2ca6d9`): captured from `play/receipt-dodge/game.html` v1.3.2 (EN-Only, no EN/KO toggle, `[가-힣]` 0) at 1200×630 with only the in-game `← HOME` / sound chrome hidden for the capture; overlaid with the official Logo A (`assets/brand/logo-A-solid.svg` geometry) in a white pill, the `FREE BROWSER GAME · NO SIGN-UP` pill, and a bottom bar `Free browser game · English · No sign-up` + `yoolabstudio.com/play/`. No `EN / KO` or `English / Korean` wording remains.
- **Cache bust `?v=2`** on `og:image` and `twitter:image` in both `play/index.html` and `play/receipt-dodge/index.html` (the wrapper's JSON-LD `image` keeps the canonical URL). `game.html` is untouched (`104,695 B`, SHA-256 `ce0ab544…6486`).
- **`/play/` → tax-tool bridge CTA** (`#pl-bridge` section under the "How YooLab games work" box, reusing `.pl-how` / `.yl-btn`): `Played the game? Now the real paperwork.` → `/tools/freelance/underpayment-penalty/` with `data-cta-tool="receipt_dodge" data-cta-placement="bridge" data-cta-campaign="receipt_dodge_bridge"`, so `cta-track.js` sends the GoatCounter event **`cta_receipt_dodge_bridge`** (same `?qa=1` / `skipgc` guard, no URL parameters added). The `100dvh` full-screen wrapper page is unchanged apart from the `?v=2` meta image URL.
- Not touched: `sitemap.xml` (46 URLs), `studio.css`, tool pages, canonical URLs, internal links.

## PR3.2 2027-01-01 — Receipt Dodge v1.3.2 (EN-Only) and the 100dvh full-screen wrapper

- **`play/receipt-dodge/game.html` is the v1.3.2 canonical build, byte-identical**: `receipt_dodge_built_v1_3_2.html` `104,695 B`, SHA-256 `ce0ab5441840e87f9773067cd623e438b226331661ee38471a62227ba4336486` (independent #품질팀 QA PASS, 100/100). EN-Only (no EN/KO toggle), hearts 3/2/1 with 1.2 s invulnerability, `$` coins, a single `← HOME` exit.
- **`/play/receipt-dodge/` is a 100dvh full-screen stage**: `<body class="yl-body pl-full">` hides the site header and footer on this page only; `.pl-bar` (duplicate `← Play` / `Full screen` bar) is removed — the game's own `← HOME` (top-left, pauses the game) is the single way back. The relay script forwards the game's `{ev:'home'}` postMessage to `/play/` (`window.location.href`) instead of counting it. The How-to-play line now says the game fills the screen.
- **`studio.css?v=4`**: PR3.2 rules appended (`body.pl-full>.site-header,body.pl-full>.site-footer{display:none}`, `.pl-game{--pl-hdr:0px}`, `.pl-stage{display:block;max-width:none;height:100dvh;min-height:0}`, `.pl-bar{display:none}`, `.pl-frame{height:100dvh}`); `partials/head.html` moved to `?v=4` and all 47 synced pages were regenerated.
- **New v1.3.2 cover art and English-only Play tile**: `assets/play/receipt-dodge-cover.png` (960×540, EN-Only start screen, no EN/KO toggle) on `/play/` with `?v=2`, and `assets/play/tile-play.webp` (640×640) redrawn from the same screen with the subtitle `Free browser game · English` (`?v=2` on the home folder tile via `data/catalog.json`).
- Not touched: `sitemap.xml` (46 URLs), tool pages' behaviour, canonical URLs and internal links.

## PR3 2027-01-01 — Play tab, Receipt Dodge v1.3.1 and the logo A mark

- **4-tab header**: `Tools · Play · Books · Templates` on all 47 synced pages (`data/catalog.json` play tab `live: true`); the home page shows four folder tiles (Play tile `assets/play/tile-play.webp`, 640×640), the footer gains a Play column and the search picks up the game — all from `scripts/sync_site.py`.
- **`/play/` hub** (indexable, self-canonical, `CollectionPage` + `ItemList` + `BreadcrumbList`, OG `og-receipt-dodge.png` 1200×630): one Receipt Dodge card (cover `assets/play/receipt-dodge-cover.png`, 960×540 real v1.3.1 start screen), a "How YooLab games work" box, the general right rail and the Related block.
- **`/play/receipt-dodge/` wrapper**: `WebApplication` (GameApplication, Offer price 0) + `BreadcrumbList`, `og:image`/`twitter:image` `og-receipt-dodge.png`, a `← Play` / `Full screen ↗` bar, `<iframe src="/play/receipt-dodge/game.html">` (no `sandbox`; `allow="autoplay; fullscreen; gamepad"`) with the stage sized `100dvh − header` (109px phone / 76px desktop), plus a How to play block, the general rail and Related.
- **`/play/receipt-dodge/game.html` is the canonical build, byte-identical**: `receipt_dodge_built_v1_3_1.html` `109,370 B`, SHA-256 `ccdf2c99d0f5048176e9067a707761d50b62cc37c75952500aa704b30b59b8d4`. QA gate kind `asset` (`GAME_ASSET_RE`): exempt from checks 1, 2, 5, 6 and 7 and never in `sitemap.xml`; check 3 fails when the wrapper does not embed it with `src="/play/<slug>/game.html"`.
- **Game events**: the game posts `{source:'yoolab-receipt-dodge', ev}` to its parent; the wrapper forwards `start · retry · gameover · share · more_games · play_1m/3m/5m` to GoatCounter as `game_receipt-dodge_<ev>` (queued until count.js is ready; QA `?qa=1` and `skipgc` send nothing). The hub CTA is tracked by `cta-track.js` as `cta_receipt-dodge_play_hub`.
- **PWA basics**: `play/receipt-dodge/manifest.json` (standalone, `start_url` `/play/receipt-dodge/`, icons `icon-192.png`, `icon-512.png` and maskable `icon-maskable-512.png`, all from the logo A badge), plus `<link rel="manifest">` and apple-touch-icon on the wrapper. No service worker: the page is not offline-capable.
- **Logo A**: `assets/brand/logo-A-solid.svg` (555 B, SHA-256 `024a71a99fa4063e68a8d500d18e216c385c5adb795f9fef764978202f3f89c7` — deep green `#1b4332` rounded badge + cream bold Y, viewBox 260×64) replaces the header mark on every page via `partials/header.html` (38px high on phones, 46px on desktop); `assets/brand/logo-A-solid-dark.svg` is the dark-theme variant. Favicons regenerated from the same badge: `favicon.svg` (repo root and `/assets/brand/`), `favicon.ico` (16/32/48), `favicon-16x16.png`, `favicon-32x32.png`, `apple-touch-icon.png` (180); icon links carry `?v=3`.
- **`sitemap.xml` 44 → 46 URLs**: the 44 existing URLs are unchanged; two appended — `https://yoolabstudio.com/play/` and `https://yoolabstudio.com/play/receipt-dodge/` (`lastmod` 2027-01-01).
- **`studio.css?v=2`** (from `partials/head.html`) carries the Play hub/wrapper styles and the new logo sizes.
- Not touched: tool pages' behaviour, canonical URLs and internal links; the non-blocking audit items (touch targets under 44px, type under 12px, grocery-cart robots) stay for a later PR.

## PR3.1 2027-01-01 — Play tab English-only copy and cover-image link (hotfix)

- **Korean removed from the Play tab**: the game title is `Receipt Dodge` everywhere (catalog item, `/play/` hub heading and ItemList, `/play/receipt-dodge/` title, OG/Twitter, `WebApplication` JSON-LD, footer Play column on all 47 pages, Related blocks). Descriptions say `English` only; the wrapper's `inLanguage` is `en-US` and its How-to-play line now mentions only the sound toggle (`EN / KO` wording dropped). `game.html` is untouched (hash unchanged) and still shows its own toggle until the next game patch.
- **Hub cover image click target**: the `/play/` card's cover `<img>` is wrapped in `<a class="pl-cover-link" href="/play/receipt-dodge/" aria-label="Play Receipt Dodge" tabindex="-1">` so picture and button both open the game at once. The cover link is out of the tab order (one keyboard stop, the `Play Receipt Dodge` button) and gets a visible focus ring; `.pl-cover-link` styles live in `studio.css?v=3` (`partials/head.html`).
- Not touched: `sitemap.xml` (46 URLs) and the 44 URL behaviour/canonicals; `hangul-tracing-worksheet` keeps its Korean content (it is a Korean alphabet practice tool).

## 4R 2026-12-31 — studio polish (⌘K, crosslinks, 2-step CTA, OG v2, chip order)

- **⌘K / Ctrl+K search**: `studio.js` focuses the existing search (the visible inline search on `/` and `/tools/`, otherwise the header search dialog — no second search box). `Escape` hides the popover and blurs the field. The desktop header button shows a `⌘K` / `Ctrl K` hint (`kbd.yl-kbd`, hidden below 900px).
- **Related tools & guides**: `data/catalog.json` carries `related` for all 31 tool pages and `hub_related` for the 9 hubs (`/tools/`, the six tool hubs, `/books/`, `/templates/`). `scripts/sync_site.py` validates every ref (live internal page, never self, never across the freelance↔meals silo) and fills the `<!-- yl:related -->` block.
- **Two-step Next block**: step 1 `Save your result` = `Print or save as PDF` + `Copy summary` (copies the page heading, the selector in the item's `copy` field and the canonical URL); step 2 `Related products & guides` = the topic product card, two tool cards, and `/books/` `/templates/` `/tools/` links. The five inline `result_cta` buttons now link to `#yl-next` and read `Save this result & see next steps →`; visible `Waitlist — …` copy became `Free checklist by email` (Kit forms stay as the optional secondary path).
- **OG v2**: legacy `og-yoolab-tools.png` ("Free tools for freelancers" / `yoolab-studio.github.io/yoolab-tools/`) is deleted; every page's `og:image` / `twitter:image` points at `og-studio.png?v=2` (41 pages) or its own tool card (4); `og:title`, `og:description`, `twitter:title`, `twitter:description`, `og:image:alt` are aligned on all 45 pages and missing twitter tags were added.
- **Category order**: catalog `groups` = Freelance and tax · Makers · Trades · Party · Learning · Meals; home `.hm-rooms` in the same order; `/tools/` jump chips/sections put `Meals` last (label `Meals`). URLs are unchanged.
- No URL added or removed: `sitemap.xml` stays at 44 URLs.

## Studio shell (2026-12-31)

One change in one place updates every page:

| What | Where |
| --- | --- |
| Tabs, cards, counts, search, right-rail dates, Next block | `data/catalog.json` |
| Header, right rail, footer, `<head>` links | `partials/*.html` |
| Colours, type, spacing, cards, folder tabs, dark theme | `studio.css` |
| Search, next tax date, theme, print | `studio.js` |

After editing any of these, run `python3 scripts/sync_site.py`, then `python3 scripts/qa_check.py`. The gate fails if a page was edited by hand and no longer matches (check 9).

- **Open a room:** a tab appears in the header, footer and search only when its `live` flag in `data/catalog.json` is `true`. Do not switch it on before the room has at least one item a visitor can use.
- **Add a tool:** add the page, one `items` entry and a 640x400 picture in `assets/cards/`, then the sitemap line. No other page needs a manual edit.
- **URLs:** `data/url-baseline-40.txt` is frozen. Those 40 addresses must stay live, self-canonical and in the sitemap (check 8).
- **Fonts:** `assets/fonts/fraunces-studio.woff2` is a 40 KB subset of Fraunces (SIL Open Font License, text next to it). Body text uses the visitor's system font.
- **Next block:** each tool page shows one product and two tools right after its calculator. Choose them with the `next` list of that tool in `data/catalog.json`.
- **Season band:** the January 15 band on the home page hides itself after `data-yl-until`. Replace it with the next date in the same place.
- `data/featured-tools.json` was removed. The home page and the hubs read `data/catalog.json`.
- `header.css`, `footer.css`, `site-rail.css` and `header-menu.js` were replaced by the files above. Older notes below that mention them describe earlier versions.

## Toolkit waitlist (updated 2026-12-30)

The Freelance Income, Expense & Tax Set-Aside Tracker Gumroad product (`is_published: false`, 2026-12-30) and the two earlier templates are unpublished. As of 2026-12-30 the repository contains **zero** `/l/...` Gumroad product links and no price or discount copy remains in the HTML.

- The five `result_inline` CTA slots (`1099-checker`, `1099-k-reconciler`, `1099-nec-2000`, `safe-harbor`, `underpayment-penalty`) keep their 1:1 structure (`<p class="result-cta" data-kit-status="waitlist">` → `data-cta-placement="result_inline"`) and link to the page's own free Kit form (`#kit-reminder` / `#kit`) with the honest label "Next update + free checklist by email →".
- The offer / template blocks on the freelance tool pages, `/tools/freelance/`, `/faq/` and the home `#templates` section are honest "Free toolkit · Coming soon" waitlist cards (`data-kit-status="waitlist"`); their old `TRACKER_URL`/`PROMO`/`OFFER_CODE` JS gates were removed.
- The footer column is now **Free toolkit**: `Free toolkit waitlist — updates by email` → `/#newsletter` (Kit form `10373460`). The generic Gumroad store link and the three free Gumroad downloads are unchanged.
- `tax-calculator`, `1099-checker`, `faq` and `hourly-rate` carry the `.estimate-notice` banner; `late-fee` states the figures are an estimate, not legal advice.

Published with GitHub Pages from the `main` branch.

## Meta / social tags (sharing and Search Console)

Every page (`/`, the eight tools and `/faq/`) carries: `<title>`, `<meta name="description">`, `<meta name="robots" content="index,follow">`, `<meta name="author" content="YooLab Studio">`, `<link rel="canonical">`, `og:type`, `og:site_name`, `og:title`, `og:description`, `og:url`, `og:image`, `og:image:type`, `og:image:width`, `og:image:height`, `og:image:alt`, and `twitter:card=summary_large_image` with `twitter:title`, `twitter:description`, `twitter:image`.

- Titles and descriptions are written as problem-sentence English long-tail search phrases (e.g. “Client Didn't Pay on Time? Calculate Overdue Invoice Late Fees | YooLab”); no keyword stuffing.
- Canonical / `og:url` use the exact live URL, directory form with a trailing slash (`https://yoolabstudio.com/tools/freelance/get-paid/`), matching the `sitemap.xml` entries.
- `<title>` = `og:title` = `twitter:title`; `<meta name="description">` = `og:description` = `twitter:description`.
- The share image is `https://yoolabstudio.com/og-studio.png?v=2` (new 1200×630 YooLab Studio card, 2026-12-31 4R), declared in `og:image`, `og:image:width/height/alt` and `twitter:image` on 41 pages; `og-1099-nec-2000.png`, `og-aca-cliff-63840.png`, `og-se-health-deduction.png` and `tools/meals/grocery-cart/pin.png` stay as the tool-specific cards for their four pages.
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

Every CTA link carries `data-cta-tool`, `data-cta-placement` and `data-cta-campaign`; since 2026-12-30 the toolkit targets are the free Kit waitlist slots, and the old external product links (with their two 1R UTM inconsistencies on `1099-checker` and `1099-k-reconciler`) are gone.

| Page | `data-cta-tool` | `data-cta-placement` | `data-cta-campaign` | target |
|---|---|---|---|---|
| `/` templates card | `hub` | `templates_card` | `hub_tracker` | `#newsletter` (waitlist) |
| `/` footer | `hub` | `footer_tracker` | `hub_tracker` | `/#newsletter` (waitlist) |
| `/tools/freelance/get-paid/` | `get-paid` | `result` | `get_paid_tool` | `#kit-reminder` |
| `/tools/freelance/late-fee/` | `late-fee` | `result` | `late_fee_tool` | `#kit-reminder` |
| `/tools/freelance/tax-calculator/` | `tax-calculator` | `result` | `tax_calc_tool` | `#kit-reminder` |
| `/tools/freelance/hourly-rate/` | `hourly-rate` | `result` | `hourly_rate_tool` | `#kit-reminder` |
| `/tools/freelance/1099-checker/` | `1099-checker` | `result_inline` + `result` | `1099_checker_tool` | `#kit-reminder` |
| `/tools/freelance/safe-harbor/` | `safe-harbor` | `result_inline` + `result` | `safe_harbor_tool` | `#kit-reminder` |
| `/tools/freelance/1099-k-reconciler/` | `1099-k-reconciler` | `result_inline` + `result` | `1099_k_reconciler_tool` | `#kit-reminder` |
| `/tools/freelance/1099-nec-2000/` | `1099-nec-2000` | `result_inline` + `result` | `1099_nec_2000_tool` | `#kit-reminder` |
| `/tools/freelance/mileage-deduction/` | `mileage-deduction` | `result` | `mileage_deduction_tool` | `#kit-reminder` |
| `/tools/freelance/underpayment-penalty/` | `underpayment-penalty` | `result_inline` + `result` | `underpayment_penalty_tool` | `#kit` |
| `/tools/freelance/business-split/` · `early-payment/` · `invoice-aging/` | tool slug | `result` | `<tool>_tool` | `#deadline-reminders` |
| `/faq/` | `faq_2027q1` | `footer` | `faq_2027q1` | `/#newsletter` |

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

## 2R 2026-12-30 zerobase IA v1 (first PR)

- **Header = 5 tabs** on all 30 sitemap pages: `Tools`, `Makers`, `Trades`, `Party`, `FAQ` (`/tools/`, `/tools/makers/`, `/tools/trades/`, `/tools/party/`, `/faq/`); mobile header stays 56px (≤64px) with the hamburger menu.
- **Right rail** (`site-rail.css` + `site-rail.js`, markup inside the global `site-footer`): fixed 260px on desktop ≥1024px; single column at the bottom below 1024px. It shows **Recent Updates** (from `data/tax_updates.json`, schema `yoolab-tax-updates-v1`, updated 2026-12-30, three confirmed items grounded in `data/tax_rates.json` — 76.5¢ 2027 mileage, $2,100 2027 1099-NEC threshold, Feb 1 2027 1099-NEC deadline), **Recent Tools** (last 3 tool pages in `localStorage` key `yoolab_recent_tools_v1`, try/catch safe fallback, same-site `/tools/{freelance|meals|makers|trades|party}/<slug>/` paths only) and a **calendar hook** (`/data/tax-deadlines-2027.ics`, 5 confirmed dates: 2027-01-15, 2027-02-01, 2027-04-15, 2027-06-15, 2027-09-15) plus the email-reminder link.
- **Coming Soon hub skeletons**: `/tools/makers/`, `/tools/trades/`, `/tools/party/` — `meta robots="noindex, follow"`, self-canonical, `Author: YooLab Studio`, not listed in `sitemap.xml`. `qa_check.py` classifies noindex-without-refresh pages as `noindex` (checks 1/2/3/7 still apply; check 6 redirect-stub rules do not; they may not be listed in the sitemap).
- **QA gate check 8 `sitemap 30 URL: file exists (HTTP 200) + self-canonical`**: `sitemap.xml` must list exactly 30 URLs; each must exist as a real HTML file in the repo and carry exactly one canonical equal to its own sitemap URL. `scripts/live_smoke.py` now also checks the live canonical on every URL. `qa-gate.yml` also runs `test_qa_check.py` and `test_live_smoke.py`.
- **Ads OFF**: no `adsbygoogle` / `googlesyndication` / `pagead` script or slot exists in the repository.

## 3R 2026-12-30 — three new tools live in the Makers and Party hubs

- **New tool pages (3)** — integrated from the 2R clean-room PASS three (verbatim calculator logic, new site chrome):
  - `/tools/makers/craft-fair-break-even/` (GPT) — Craft Fair Break-Even Calculator
  - `/tools/makers/wholesale-price-calculator/` (GPT) — Wholesale Price Calculator
  - `/tools/party/presentation-night-ideas/` (Claude) — Presentation Night Idea Generator
  Each is indexable (`robots: index,follow`), self-canonical, `Author: YooLab Studio`, 5-tab header, right rail (`site-rail.css`/`site-rail.js`), B8 QA guard (`?qa=1` + `/qa-banner.js`), JSON-LD (WebApplication + BreadcrumbList, FAQPage on the party tool), no ads, no old `/l/hbizts` links.
- **Hubs that went live**: `/tools/makers/` (2 tools) and `/tools/party/` (1 tool) are now real hubs — `robots: index,follow`, listed in `sitemap.xml`. `/tools/trades/` has no tool yet and stays a `noindex, follow` Coming Soon skeleton (not in the sitemap).
- **Existing 30 URLs preserved 100%** (no moves, no redirects); `/tools/` directory and the home page now list 26 tools (`numberOfItems: 26`).
- **`site-rail.js` Recent Tools** accepts `/tools/{freelance|meals|makers|trades|party}/<slug>/` paths, so the new tools are recorded like the existing ones.
- **Rail fallback text**: the static Recent Updates item 2 now reads `2027 1099-NEC threshold: $2,100 per payer`, identical to the `data/tax_updates.json` title (2R non-blocking note ①).
- **QA gate check 8** is `sitemap URL count: file exists (HTTP 200) + self-canonical`: 3R pinned `EXPECTED_SITEMAP_URLS = 35` (4R: 40). `test_qa_check.py` updated to match.
- **Known deferred (2R non-blocking note ②)**: the five meals pages still carry the inert `TRACKER_URL = ""` template gate (card hidden, no user-visible effect). Left as-is to avoid touching live JS in five working pages during this PR.

## 4R 2026-12-30 — three revised tools live: Trades, Makers and a new Learning hub

- **New tool pages (3)** — the 3R revised tools that passed PICKLE4 re-QA (PASS 96/100), integrated into the site chrome (calculator logic verbatim; own header/footer stripped; path normalised from the standalone `.html` / `/tools/business/` canonicals):
  - `/tools/trades/contractor-job-profit-calculator/` (Gemini) — Contractor Job Profit & Estimate-vs-Actual Calculator (canonical normalised from `/tools/business/contractor-job-profit-calculator.html`)
  - `/tools/makers/craft-fair-breakeven-pricing-calculator/` (Gemini) — Maker & Craft Fair Break-Even & Pricing Calculator (canonical normalised from `/tools/makers/craft-fair-breakeven-pricing-calculator.html`)
  - `/tools/learning/hangul-tracing-worksheet/` (Claude) — Hangul Tracing Worksheet Maker (canonical already `/tools/learning/hangul-tracing-worksheet/`)
  Each is indexable (`robots: index,follow`), self-canonical, `Author: YooLab Studio`, 5-tab header, right rail, B8 QA guard (`?qa=1` + `/qa-banner.js`), JSON-LD (WebApplication + BreadcrumbList; FAQPage on the Hangul tool), no ads, no old `/l/hbizts` links. The standalone product CTA boxes pointed at the non-existent `/#products` anchor and were replaced with the site's honest free-toolkit waitlist CTA (`/#newsletter`).
- **Hubs that went live**: `/tools/trades/` (was the last `noindex, follow` Coming Soon skeleton) and the new `/tools/learning/` hub are indexable CollectionPages listed in `sitemap.xml`; `/tools/makers/` now lists 3 tools.
- **Existing 35 URLs preserved 100%** (no moves, no redirects); `/tools/` directory and the home page now list 29 tools (`numberOfItems: 29`), and `data/featured-tools.json` `counts.total_tools` / `see_all.label` are 29 (3R non-blocking note ㉠).
- **`site-rail.js` Recent Tools** accepts `/tools/{freelance|meals|makers|trades|party|learning}/<slug>/` paths.
- **QA gate check 8** `EXPECTED_SITEMAP_URLS = 40` (3R's 35 + 3 revised tool pages + 2 live hubs: trades, learning). `test_qa_check.py` updated to match.
- **Known deferred**: `meals` 5p `TRACKER_URL = ""` still untouched; `tool-vault` r4 lives outside the repo (see `#글로벌팀` attachment).

## Sitemap / robots (GSC readiness)

- `sitemap.xml` lists the 40 live HTTPS URLs (2R's 30 unchanged + 3R's 3 tool pages + 2 hubs + 4R's 3 revised tool pages + 2 hubs that went live: trades, learning), no trailing-slash mismatch against canonical URLs, and no extra parameters. No noindex hub skeletons remain.
- `robots.txt` allows all crawling (`User-agent: *` / `Allow: /`) and points to `Sitemap: https://yoolabstudio.com/sitemap.xml`.
- `.nojekyll` keeps GitHub Pages from re-processing the files.
