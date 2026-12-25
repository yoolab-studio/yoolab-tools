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
- [ ] **`Worked examples`** section has at least 2 concrete examples, each verified against live calculator output
- [ ] Legal / estimate disclaimer is included (e.g. `Estimate only, not tax advice`) — no `guarantee` or `always` wording
- [ ] Official sources are cited and every numeric table / constant / tax-year threshold is double-checked

## SEO, Tracking & QA Guard

- [ ] `canonical`, `og:url`, `og:image` (1200×630) + `og:image:alt`, and `meta description` (≤ 155 characters) are set; `sitemap.xml` updated if a new URL was added
- [ ] `GoatCounter` is wired, and the QA guard holds: `?qa=1`, `?utm_source=qa`, `localStorage.skipgc='t'` → 0 external requests
- [ ] `Kit` form `10373460` hidden defaults (`fields[utm_campaign]`, `fields[src]`) are set and the `?utm_campaign=` / `?src=` query override is still preserved
- [ ] No duplicate event tracking (shared scripts loaded once, one event per action)

## Verification

- [ ] Playwright, logged out, with `?qa=1`, checked at `1280×900` and `390×844`: overflow `0`, `pageerror` `0`, `console.error` `0`
- [ ] `Do not merge` / release date confirmed

## Evidence

<!-- Screenshots, verification JSON paths, SHA-256 values. -->

## Reviewer notes

<!-- What the cross-check should look at first, and known follow-ups. -->
