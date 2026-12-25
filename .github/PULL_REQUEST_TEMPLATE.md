<!--
YooLab Studio · yoolab-tools
This is a public repository: write the PR title, description, commit messages and file content in English.

Fill in every section that applies. If a section does not apply (e.g. a docs- or chore-only PR),
write "N/A — <one-line reason>" instead of deleting it.
-->

## Summary

<!-- What changed and why (2–4 lines). -->

- **What changed:**
- **Linked round / issue:**
- **Target release date:** `YYYY-MM-DD`

## Quality & Anti-Low-Quality Gate

For every new or updated free web tool:

- [ ] **`How to use`** section has 4 clear steps that match the real UI flow (same order as the fields and buttons a visitor sees)
- [ ] **`Worked examples`** section has at least 2 concrete examples showing inputs, result and rounding; at least one boundary case (zero / cap / threshold) is checked against an independent source or hand calculation, not only live calculator output
- [ ] **Disclaimer** sits next to the result and states the tax year / jurisdiction + last-reviewed date; no `guarantee`, `always`, `100% accurate` or `you will save/owe` wording
- [ ] Official sources are cited and every numeric table / constant / tax-year threshold is double-checked

## SEO, Tracking & QA Guard

- [ ] Unique `<title>` / `H1` and `og:title` / `og:description` / `og:type` are set; `og:url`, `og:image` (1200×630) + `og:image:alt`, and `meta description` (≤ 155 characters) are set
- [ ] `canonical` is an absolute URL and matches `sitemap.xml` + internal links (including the trailing slash); a new page is linked from the hub/index and indexable (no stray `noindex`); `sitemap.xml` updated if a new URL was added
- [ ] `GoatCounter` is wired, and the QA guard holds: `?qa=1`, `?utm_source=qa`, `localStorage.skipgc='t'` → **0 tracking requests** (font/CDN requests are not tracking); no test submissions to the live Kit list during QA
- [ ] Inbound `utm_source` / `utm_medium` / `utm_campaign` / `utm_content` are preserved (or intentionally mapped) on outbound CTAs and the Kit form; no PII in UTM values or event names
- [ ] `Kit` form `10373460` hidden defaults (`fields[utm_campaign]`, `fields[src]`) are set and the `?utm_campaign=` / `?src=` query override is still preserved
- [ ] No duplicate event tracking (shared scripts loaded once, one event per action)

## Verification

- [ ] Playwright, logged out, with `?qa=1`, checked at `1280×900` and `390×844`: overflow `0`, `pageerror` `0`, `console.error` `0`
- [ ] Evidence is tied to the tested head SHA; after any new push the affected boxes are re-checked; post-merge live 200 / canonical / sitemap re-verified
- [ ] `Do not merge` / release date confirmed

## Evidence

<!-- Screenshots, verification JSON paths, SHA-256 values, tested head SHA. -->

## Reviewer notes

<!-- What the cross-check should look at first, and known follow-ups. -->
