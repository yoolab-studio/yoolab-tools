#!/usr/bin/env python3
"""Static QA gate for the yoolab-tools site (Python 3 standard library only).

Runs nine local, deterministic checks against the repository's HTML files,
sitemap.xml and the inline/script tags. It never touches the network, so it is
safe to run on every pull request and finishes in about a second.

  1. canonical     Every non-stub page has exactly one <link rel="canonical">
                   pointing at its own absolute https://yoolabstudio.com/ URL.
  2. stub-links    Every internal href/src, og:url and JSON-LD URL, resolved
                   with urllib.parse.urljoin against the page's own URL, plus
                   every RSS <link>, must not land on one of the redirect stub
                   paths (the relative-link regression that PR #21 fixed).
  3. broken-links  Every resolved internal link must exist as a file (or
                   {dir}/index.html) in the repository.
  4. silo-links    Freelance pages must not link to meal tools and meal pages
                   must not link to freelance tools in their body / Related
                   Tools areas (the global site-header and site-footer are
                   excluded).
  5. sitemap       Every <loc> in sitemap.xml matches a real non-stub page,
                   no redirect stub URL is listed, and no non-stub page is
                   missing.
  6. stubs         Every redirect stub has robots noindex, a canonical, a
                   meta refresh and a location.replace() script that all point
                   at the same existing non-stub destination URL, and the
                   script preserves location.search and location.hash.
  7. b8-qa-guard   Every non-stub content page ships the B8 QA ("test mode")
                   guard: an inline window.goatcounter assignment whose path()
                   function returns null for ?qa=1 / ?qa=true / ?utm_source=qa,
                   and a <script src="/qa-banner.js"> tag that draws the QA
                   banner. A page missing either one FAILS. The optional
                   no_events flag is reported as a WARN only and never fails
                   the gate.
  8. baseline      The 40 URLs that were indexed before the studio redesign
                   (data/url-baseline-40.txt, frozen by SHA-256) are all still
                   in sitemap.xml, and every sitemap URL is a real HTML file
                   (HTTP 200 on GitHub Pages) whose one canonical is itself.
  9. shared-parts  Header tabs, right rail, footer, cards, counts and the Next
                   block on every page match partials/ and data/catalog.json
                   (same code as scripts/sync_site.py --check).

Page kinds: "page" (indexable content page — must be in sitemap.xml),
"noindex" (noindex without meta refresh, e.g. a Coming Soon hub — canonical,
links and QA guard are checked, it must NOT be in sitemap.xml, and it is
exempt from the redirect-stub check 6), "stub"
(redirect stub: noindex + meta refresh + location.replace), "asset"
(embedded game document play/<slug>/game.html — the self-contained, CSP-locked
game build loaded in an iframe by its indexable wrapper play/<slug>/index.html;
exempt from checks 1, 2, 5, 6 and 7 because it is kept byte-identical to the
canonical build and carries no site chrome; its wrapper must embed it with a
src to /play/<slug>/game.html, checked under check 3), "non-html".

Exit code 0 when every check passes, 1 when any check fails. Failures print
the file, line and reason for each violation; non-blocking warnings (check 7
no_events) are printed separately.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import posixpath
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_site  # noqa: E402

SITE = "https://yoolabstudio.com"
INTERNAL_HOSTS = {"yoolabstudio.com", "www.yoolabstudio.com"}
VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}
SKIP_URI_SCHEMES = ("mailto:", "tel:", "javascript:", "data:", "sms:", "blob:", "about:")
SILOS = ("freelance", "meals")
# Embedded game assets (Play tab, 2027-01-01): play/<slug>/game.html is the
# self-contained, CSP-locked game document that the indexable wrapper page
# play/<slug>/index.html loads in an iframe. The raw file is kept byte-identical
# to the canonical build (sha256 preserved), so it has no canonical, no site
# chrome and no GoatCounter guard: classified as kind "asset", it must not be
# in sitemap.xml and must be embedded (src) by its sibling wrapper page.
GAME_ASSET_RE = re.compile(r"^play/[a-z0-9-]+/game\.html$")


# ---------------------------------------------------------------------------
# HTML parsing helpers
# ---------------------------------------------------------------------------

class PageParser(HTMLParser):
    """Collect links, meta/link tags, canonical links and JSON-LD blocks.

    Each link records whether it appears inside a global chrome region
    (<header class="site-header">, <footer class="site-footer"> or the primary
    navigation <nav class="nav" aria-label="Primary">), which check 4 excludes.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_seen = False
        self.links: list[dict] = []       # href/src attributes
        self.canonicals: list[dict] = []  # <link rel="canonical">
        self.meta_urls: list[dict] = []   # <meta property="og:url">
        self.metas: list[dict] = []       # <meta>
        self.jsonld_blocks: list[dict] = []
        self.scripts: list[dict] = []     # <script> tags (src + inline text)
        self._stack: list[str] = []
        self._skip_depth: int | None = None
        self._jsonld: dict | None = None
        self._script: dict | None = None

    # -- tag handlers -------------------------------------------------------
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._start(tag, attrs, self_closing=False)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._start(tag, attrs, self_closing=True)

    def _start(self, tag: str, attrs: list[tuple[str, str | None]], self_closing: bool) -> None:
        tag = tag.lower()
        line = self.getpos()[0]
        amap: dict[str, str] = {}
        for key, value in attrs:
            amap[key.lower()] = value if value is not None else ""
        classes = amap.get("class", "").split()

        if tag == "html":
            self.html_seen = True

        is_global_region = (
            (tag == "header" and "site-header" in classes)
            or (tag == "footer" and "site-footer" in classes)
            or (
                tag == "nav"
                and "nav" in classes
                and amap.get("aria-label", "").strip().lower() == "primary"
            )
        )

        if not self_closing and tag not in VOID_TAGS:
            self._stack.append(tag)
            if is_global_region and self._skip_depth is None:
                self._skip_depth = len(self._stack)

        in_global = self._skip_depth is not None

        for attr in ("href", "src"):
            if attr in amap:
                self.links.append({
                    "attr": attr,
                    "value": amap[attr],
                    "line": line,
                    "in_global": in_global,
                })

        if tag == "link":
            rel = amap.get("rel", "").lower().split()
            if "canonical" in rel:
                self.canonicals.append({"href": amap.get("href", ""), "line": line})

        if tag == "meta":
            self.metas.append({
                "name": amap.get("name", "").strip().lower(),
                "http-equiv": amap.get("http-equiv", "").strip().lower(),
                "content": amap.get("content", ""),
                "line": line,
            })
            if amap.get("property", "").strip().lower() == "og:url" and amap.get("content", "").strip():
                self.meta_urls.append({
                    "attr": "og:url",
                    "value": amap.get("content", "").strip(),
                    "line": line,
                    "in_global": in_global,
                })

        if tag == "script" and not self_closing:
            script = {
                "line": line,
                "src": amap.get("src", "").strip(),
                "type": amap.get("type", "").strip().lower(),
                "parts": [],
                "inline": "",
            }
            self.scripts.append(script)
            self._script = script
            if script["type"] == "application/ld+json":
                self._jsonld = {"line": line, "parts": []}

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "script" and self._jsonld is not None:
            self.jsonld_blocks.append({
                "line": self._jsonld["line"],
                "raw": "".join(self._jsonld["parts"]),
            })
            self._jsonld = None
        if tag == "script" and self._script is not None:
            self._script["inline"] = "".join(self._script.pop("parts"))
            self._script = None
        if tag in VOID_TAGS:
            return
        if tag in self._stack:
            while self._stack:
                if self._stack.pop() == tag:
                    break
        if self._skip_depth is not None and len(self._stack) < self._skip_depth:
            self._skip_depth = None

    def handle_data(self, data: str) -> None:
        if self._jsonld is not None:
            self._jsonld["parts"].append(data)
        if self._script is not None:
            self._script["parts"].append(data)


# ---------------------------------------------------------------------------
# Path / URL helpers
# ---------------------------------------------------------------------------

def page_url(rel: str) -> str:
    """Canonical absolute URL for a repository-relative HTML file."""
    directory = posixpath.dirname(rel)
    base = posixpath.basename(rel)
    if base == "index.html":
        return f"{SITE}/{directory}/" if directory else f"{SITE}/"
    return f"{SITE}/{rel}"


def candidates_for_path(path: str) -> list[str]:
    """Repository-relative files a URL path could resolve to."""
    rel = unquote(path or "/").lstrip("/")
    if rel == "":
        return ["index.html"]
    if rel.endswith("/"):
        return [rel + "index.html"]
    out = [rel]
    if not rel.lower().endswith(".html"):
        out.append(rel + "/index.html")
    return out


def resolve_internal(base_url: str, raw_value: str):
    """Return (joined_url, parsed) for an internal link, or None to skip.

    Uses urljoin against the page's own URL so relative links are normalised
    exactly as a browser on that page would resolve them.
    """
    value = raw_value.strip()
    if not value:
        return None
    if value.lower().startswith(SKIP_URI_SCHEMES):
        return None
    joined = urljoin(base_url, value)
    parsed = urlparse(joined)
    if parsed.scheme not in ("http", "https"):
        return None
    if (parsed.hostname or "").lower() not in INTERNAL_HOSTS:
        return None
    return joined, parsed


def is_url_like(value: str) -> bool:
    """Heuristic for URL strings inside JSON-LD values."""
    if not value or any(ch.isspace() for ch in value):
        return False
    if value.startswith(("http://", "https://", "//", "/", "./", "../")):
        return True
    if "/" in value and re.fullmatch(r"[A-Za-z0-9._~%!$&'()*+,;=:@/?#-]+", value):
        return True
    if re.search(r"\.(?:html?|xml|php)(?:[?#].*)?$", value, re.I):
        return True
    return False


def jsonld_urls(blocks: list[dict]) -> tuple[list[dict], list[dict]]:
    """Extract URL-like strings (with 1-based line numbers) from JSON-LD blocks.

    Returns (urls, errors). Each URL dict: {"value", "line"}.
    """
    urls: list[dict] = []
    errors: list[dict] = []

    def walk(node) -> None:
        if isinstance(node, dict):
            for child in node.values():
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)
        elif isinstance(node, str) and is_url_like(node):
            urls.append({"value": node})

    for block in blocks:
        raw = block["raw"].strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            errors.append({"line": block["line"], "message": f"invalid JSON-LD: {exc}"})
            continue
        before = len(urls)
        walk(data)
        raw_text = block["raw"]
        for entry in urls[before:]:
            idx = raw_text.find(entry["value"])
            entry["line"] = block["line"] + (raw_text[:idx].count("\n") if idx >= 0 else 0)

    return urls, errors


# ---------------------------------------------------------------------------
# B8 QA guard helpers (check 7)
# ---------------------------------------------------------------------------

QA_BANNER_PATH = "/qa-banner.js"
# Tokens every inline window.goatcounter path() guard carries: it tests
# location.search for qa= / utm_source=qa and returns null (no count) for them.
GOATCOUNTER_QA_TOKENS = ("location.search", "qa=", "utm_source=qa", "null")


def is_qa_path_guard(script_text: str) -> bool:
    """True for an inline window.goatcounter whose path() returns null on QA visits."""
    match = re.search(r"window\.goatcounter\s*=\s*\{", script_text)
    if not match:
        return False
    body = script_text[match.end():]
    if not re.search(r"\bpath\s*:\s*function\s*\(", body):
        return False
    return all(token in body for token in GOATCOUNTER_QA_TOKENS)


def qa_banner_script(page: dict) -> dict | None:
    """Return the <script> tag loading /qa-banner.js on this page, if any."""
    for script in page["parser"].scripts:
        src = script["src"]
        if not src:
            continue
        resolved = urljoin(page["base_url"], src)
        if urlparse(resolved).path == QA_BANNER_PATH:
            return script
    return None


# ---------------------------------------------------------------------------
# Repository scan
# ---------------------------------------------------------------------------

def list_files(root: Path) -> set[str]:
    files: set[str] = set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d != ".git")
        for name in sorted(filenames):
            files.add(Path(dirpath, name).relative_to(root).as_posix())
    return files


def parse_pages(root: Path) -> list[dict]:
    pages: list[dict] = []
    for rel in sorted(f for f in list_files(root) if f.lower().endswith(".html")):
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
        parser = PageParser()
        parser.feed(text)
        parser.close()

        noindex = any(
            meta["name"] == "robots" and "noindex" in meta["content"].lower()
            for meta in parser.metas
        )
        has_refresh = any(meta["http-equiv"] == "refresh" for meta in parser.metas)

        if not parser.html_seen:
            kind = "non-html"
        elif has_refresh:
            kind = "stub"
        elif GAME_ASSET_RE.match(rel):
            kind = "asset"
        elif noindex:
            kind = "noindex"
        else:
            kind = "page"

        urls, errors = jsonld_urls(parser.jsonld_blocks)
        pages.append({
            "rel": rel,
            "text": text,
            "parser": parser,
            "kind": kind,
            "jsonld_urls": urls,
            "jsonld_errors": errors,
            "base_url": page_url(rel) if parser.html_seen else SITE + "/",
        })
    return pages


def evaluate_links(page: dict, file_set: set[str], stub_files: set[str]) -> list[dict]:
    """Resolve every href/src and JSON-LD URL on a non-stub page."""
    records: list[dict] = []
    entries: list[dict] = []
    for link in page["parser"].links:
        entries.append({
            "source": "attr",
            "attr": link["attr"],
            "raw": link["value"],
            "line": link["line"],
            "in_global": link["in_global"],
        })
    for item in page["parser"].meta_urls:
        entries.append({
            "source": "meta",
            "attr": item["attr"],
            "raw": item["value"],
            "line": item["line"],
            "in_global": item["in_global"],
        })
    for item in page["jsonld_urls"]:
        entries.append({
            "source": "json-ld",
            "attr": "json-ld",
            "raw": item["value"],
            "line": item["line"],
            "in_global": False,
        })

    for entry in entries:
        resolved = resolve_internal(page["base_url"], entry["raw"])
        if resolved is None:
            continue
        joined, parsed = resolved
        path = parsed.path or "/"
        candidates = candidates_for_path(path)
        existing = [c for c in candidates if c in file_set]
        stub_hit = next((c for c in candidates if c in stub_files), None)
        records.append({
            **entry,
            "joined": joined,
            "path": path,
            "candidates": candidates,
            "exists": bool(existing),
            "stub": stub_hit,
            "target": existing[0] if existing else candidates[0],
        })
    return records


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def violation(check: str, file: str, line: int | None, message: str, detail: str) -> dict:
    return {"check": check, "file": file, "line": line, "message": message, "detail": detail}


def run_checks(root: Path) -> tuple[list[dict], list[dict], dict]:
    file_set = list_files(root)
    pages = parse_pages(root)

    non_html = [p for p in pages if p["kind"] == "non-html"]
    stubs = [p for p in pages if p["kind"] == "stub"]
    assets = [p for p in pages if p["kind"] == "asset"]
    real_pages = [p for p in pages if p["kind"] == "page"]
    noindex_pages = [p for p in pages if p["kind"] == "noindex"]
    content_pages = real_pages + noindex_pages
    stub_files = {p["rel"] for p in stubs}
    noindex_files = {p["rel"] for p in noindex_pages}
    page_files = {p["rel"] for p in real_pages}

    violations: list[dict] = []
    stats: dict = {}

    # -- 1. canonical -------------------------------------------------------
    # Indexable pages AND noindex content pages (Coming Soon hubs) carry exactly
    # one self-referencing canonical.
    canonical_violations = 0
    for page in content_pages:
        rel = page["rel"]
        canonicals = page["parser"].canonicals
        expected = page_url(rel)
        if len(canonicals) != 1:
            canonical_violations += 1
            violations.append(violation(
                "1", rel, canonicals[1]["line"] if len(canonicals) > 1 else None,
                "canonical count", f"expected exactly 1 <link rel=\"canonical\">, found {len(canonicals)}",
            ))
            continue
        href = canonicals[0]["href"].strip()
        if href != expected:
            canonical_violations += 1
            violations.append(violation(
                "1", rel, canonicals[0]["line"], "canonical mismatch",
                f"canonical=\"{href}\" expected \"{expected}\"",
            ))

    # -- Evaluate every content page's links once (checks 2, 3, 4) ---------
    link_records_by_page: dict[str, list[dict]] = {}
    for page in content_pages:
        link_records_by_page[page["rel"]] = evaluate_links(page, file_set, stub_files)
        for err in page["jsonld_errors"]:
            violations.append(violation(
                "2", page["rel"], err["line"], "unparseable JSON-LD", err["message"],
            ))

    stub_link_violations = 0
    broken_link_violations = 0
    total_internal_links = 0
    for page in content_pages:
        rel = page["rel"]
        for rec in link_records_by_page[rel]:
            total_internal_links += 1
            if rec["stub"] is not None:
                stub_link_violations += 1
                violations.append(violation(
                    "2", rel, rec["line"], "link targets redirect stub",
                    f"{rec['attr']}=\"{rec['raw']}\" -> {rec['joined']} (stub: {rec['stub']})",
                ))
            if not rec["exists"]:
                broken_link_violations += 1
                violations.append(violation(
                    "3", rel, rec["line"], "broken internal link",
                    f"{rec['attr']}=\"{rec['raw']}\" -> {rec['joined']} (tried: {', '.join(rec['candidates'])})",
                ))

    # -- Embedded game assets (play/<slug>/game.html) -----------------------
    # An asset is exempt from the content-page checks, but it may only exist
    # when its wrapper play/<slug>/index.html embeds it (iframe src), so a raw
    # game file can never go live without the SEO/OG wrapper around it.
    game_asset_violations = 0
    for asset in assets:
        rel = asset["rel"]
        slug = rel.split("/")[1]
        wrapper = f"play/{slug}/index.html"
        refs = [
            rec for rec in link_records_by_page.get(wrapper, [])
            if rec["attr"] == "src" and unquote(rec["path"] or "") == "/" + rel
        ]
        if not refs:
            game_asset_violations += 1
            violations.append(violation(
                "3", rel, None, "game asset not embedded by its wrapper page",
                f"{wrapper} has no src to /{rel} (the indexable wrapper must load the game in an iframe)",
            ))

    # -- 4. silo cross-links ------------------------------------------------
    silo_pages_checked = 0
    silo_body_links_checked = 0
    silo_violations = 0
    for page in real_pages:
        rel = page["rel"]
        silo = next((s for s in SILOS if rel.startswith(f"tools/{s}/")), None)
        if silo is None:
            continue
        silo_pages_checked += 1
        other = "meals" if silo == "freelance" else "freelance"
        other_dir = f"tools/{other}"
        for rec in link_records_by_page[rel]:
            if rec["in_global"]:
                continue
            silo_body_links_checked += 1
            target_path = unquote(rec["path"]).lstrip("/").rstrip("/")
            if target_path == other_dir or target_path.startswith(other_dir + "/"):
                silo_violations += 1
                violations.append(violation(
                    "4", rel, rec["line"], f"{silo} page cross-links to {other} silo",
                    f"{rec['attr']}=\"{rec['raw']}\" -> {rec['joined']} (outside global site-header/site-footer)",
                ))

    # -- RSS/Atom feed <link> values (part of check 2 and check 3) -----------
    rss_link_count = 0
    rss_files = sorted(f for f in file_set if f.lower().endswith(".xml") and f != "sitemap.xml")
    for rel in rss_files:
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
        try:
            xml_root = ET.fromstring(text)
        except ET.ParseError:
            continue
        for element in xml_root.iter():
            local = element.tag.rsplit("}", 1)[-1]
            raw = None
            if local == "link" and (element.text or "").strip():
                raw = element.text.strip()
            elif local == "link" and element.attrib.get("href"):
                raw = element.attrib["href"].strip()
            if not raw:
                continue
            resolved = resolve_internal(SITE + "/", raw)
            if resolved is None:
                continue
            joined, parsed = resolved
            rss_link_count += 1
            candidates = candidates_for_path(parsed.path or "/")
            existing = [c for c in candidates if c in file_set]
            stub_hit = next((c for c in candidates if c in stub_files), None)
            idx = text.find(raw)
            line = text[:idx].count("\n") + 1 if idx >= 0 else None
            if stub_hit is not None:
                stub_link_violations += 1
                violations.append(violation(
                    "2", rel, line, "RSS link targets redirect stub",
                    f"<link>{raw}</link> -> {joined} (stub: {stub_hit})",
                ))
            if not existing:
                broken_link_violations += 1
                violations.append(violation(
                    "3", rel, line, "broken internal link in RSS feed",
                    f"<link>{raw}</link> -> {joined} (tried: {', '.join(candidates)})",
                ))

    # -- 5. sitemap.xml -----------------------------------------------------
    sitemap_rel = "sitemap.xml"
    sitemap_path = root / sitemap_rel
    sitemap_locs: list[str] = []
    sitemap_violations = 0
    sitemap_targets: set[str] = set()
    if not sitemap_path.is_file():
        sitemap_violations += 1
        violations.append(violation("5", sitemap_rel, None, "missing sitemap", "sitemap.xml not found"))
    else:
        try:
            tree = ET.parse(sitemap_path)
            for element in tree.getroot().iter():
                if element.tag.rsplit("}", 1)[-1] == "loc" and element.text:
                    sitemap_locs.append(element.text.strip())
        except ET.ParseError as exc:
            sitemap_violations += 1
            violations.append(violation("5", sitemap_rel, None, "sitemap XML parse error", str(exc)))

        seen_locs: dict[str, int] = {}
        for loc in sitemap_locs:
            parsed = urlparse(loc)
            host = (parsed.hostname or "").lower()
            if parsed.scheme != "https" or host not in INTERNAL_HOSTS or parsed.query or parsed.fragment:
                sitemap_violations += 1
                violations.append(violation(
                    "5", sitemap_rel, None, "invalid sitemap loc",
                    f"{loc} (must be an absolute https URL on {INTERNAL_HOSTS} without query/fragment)",
                ))
                continue
            if loc in seen_locs:
                sitemap_violations += 1
                violations.append(violation("5", sitemap_rel, None, "duplicate sitemap loc", loc))
                continue
            seen_locs[loc] = 1

            candidates = candidates_for_path(parsed.path or "/")
            stub_hit = next((c for c in candidates if c in stub_files), None)
            existing = [c for c in candidates if c in file_set]
            if stub_hit is not None:
                sitemap_violations += 1
                violations.append(violation(
                    "5", sitemap_rel, None, "sitemap lists redirect stub URL",
                    f"{loc} (stub: {stub_hit})",
                ))
            elif not existing:
                sitemap_violations += 1
                violations.append(violation(
                    "5", sitemap_rel, None, "sitemap loc has no matching file",
                    f"{loc} (tried: {', '.join(candidates)})",
                ))
            elif existing[0] not in page_files:
                sitemap_violations += 1
                violations.append(violation(
                    "5", sitemap_rel, None, "sitemap loc is not an indexable page",
                    f"{loc} -> {existing[0]}" + (" (noindex page)" if existing[0] in noindex_files else ""),
                ))
            else:
                target = existing[0]
                sitemap_targets.add(target)
                expected_url = page_url(target)
                if loc != expected_url:
                    sitemap_violations += 1
                    violations.append(violation(
                        "5", sitemap_rel, None, "sitemap loc is not the canonical URL",
                        f"{loc} (expected {expected_url})",
                    ))

        for rel in sorted(page_files - sitemap_targets):
            sitemap_violations += 1
            violations.append(violation(
                "5", sitemap_rel, None, "non-stub page missing from sitemap",
                f"{rel} ({page_url(rel)})",
            ))

    # -- 6. redirect stub integrity ----------------------------------------
    refresh_re = re.compile(r"^\s*\d+\s*;\s*url\s*=\s*(.+?)\s*$", re.I)
    replace_re = re.compile(r"location\.replace\s*\(\s*(?:\"([^\"]+)\"|'([^']+)')")
    replace_call_re = re.compile(r"location\.replace\s*\(([^)]*)\)")
    stub_violations = 0

    for page in stubs:
        rel = page["rel"]
        parser = page["parser"]
        text = page["text"]

        def add_stub_violation(line: int | None, message: str, detail: str) -> None:
            nonlocal stub_violations
            stub_violations += 1
            violations.append(violation("6", rel, line, message, detail))

        # robots noindex
        noindex_meta = next(
            (m for m in parser.metas if m["name"] == "robots" and "noindex" in m["content"].lower()),
            None,
        )
        if noindex_meta is None:
            add_stub_violation(None, "stub missing noindex", "no <meta name=\"robots\" content=\"noindex\"> found")

        # canonical
        canonicals = parser.canonicals
        canonical_href = None
        if len(canonicals) != 1:
            add_stub_violation(
                canonicals[1]["line"] if len(canonicals) > 1 else None,
                "stub canonical count", f"expected exactly 1 canonical, found {len(canonicals)}",
            )
        else:
            canonical_href = canonicals[0]["href"].strip()
            if not canonical_href:
                add_stub_violation(canonicals[0]["line"], "stub canonical empty", "canonical href is empty")
                canonical_href = None

        # meta refresh
        refresh_metas = [m for m in parser.metas if m["http-equiv"] == "refresh"]
        refresh_url = None
        if len(refresh_metas) != 1:
            add_stub_violation(
                refresh_metas[1]["line"] if len(refresh_metas) > 1 else None,
                "stub meta refresh count", f"expected exactly 1 meta http-equiv=refresh, found {len(refresh_metas)}",
            )
        else:
            match = refresh_re.match(refresh_metas[0]["content"])
            if not match:
                add_stub_violation(
                    refresh_metas[0]["line"], "stub meta refresh malformed",
                    f"content=\"{refresh_metas[0]['content']}\"",
                )
            else:
                refresh_url = match.group(1).strip().strip('"\'')

        # location.replace()
        replaces = [next(g for g in m.groups() if g) for m in replace_re.finditer(text)]
        replace_url = None
        replace_line = None
        first_replace = replace_re.search(text)
        if first_replace:
            replace_line = text[:first_replace.start()].count("\n") + 1
        if not replaces:
            add_stub_violation(None, "stub missing location.replace", "no location.replace(\"...\") script found")
        else:
            replace_url = replaces[0].strip()
            if any(r.strip() != replace_url for r in replaces[1:]):
                add_stub_violation(replace_line, "stub location.replace mismatch",
                                   f"multiple location.replace targets: {replaces}")
            calls = replace_call_re.findall(text)
            if not calls or any("location.search" not in call or "location.hash" not in call for call in calls):
                add_stub_violation(
                    replace_line, "stub location.replace does not preserve search/hash",
                    "location.replace() must append location.search + location.hash",
                )

        # destinations must agree with each other
        targets = {
            "canonical": canonical_href,
            "meta refresh": refresh_url,
            "location.replace": replace_url,
        }
        present = {name: url for name, url in targets.items() if url}
        distinct = set(present.values())
        if len(distinct) > 1:
            add_stub_violation(
                canonicals[0]["line"] if len(canonicals) == 1 else None,
                "stub destination mismatch",
                "; ".join(f"{name}={url}" for name, url in present.items()),
            )

        # destination must be an existing non-stub page at its canonical URL
        destination = canonical_href or refresh_url or replace_url
        if destination:
            dest = urlparse(destination)
            if dest.scheme != "https" or (dest.hostname or "").lower() not in INTERNAL_HOSTS \
                    or dest.query or dest.fragment:
                add_stub_violation(
                    canonicals[0]["line"] if len(canonicals) == 1 else None,
                    "stub destination is not an internal canonical URL", destination,
                )
            else:
                cands = candidates_for_path(dest.path or "/")
                existing = [c for c in cands if c in file_set]
                if not existing:
                    add_stub_violation(
                        canonicals[0]["line"] if len(canonicals) == 1 else None,
                        "stub destination file not found", f"{destination} (tried: {', '.join(cands)})",
                    )
                elif existing[0] in stub_files:
                    add_stub_violation(
                        canonicals[0]["line"] if len(canonicals) == 1 else None,
                        "stub destination is another stub", f"{destination} -> {existing[0]}",
                    )
                elif existing[0] not in page_files:
                    add_stub_violation(
                        canonicals[0]["line"] if len(canonicals) == 1 else None,
                        "stub destination is not a non-stub page", f"{destination} -> {existing[0]}",
                    )
                else:
                    expected_dest = page_url(existing[0])
                    if destination != expected_dest:
                        add_stub_violation(
                            canonicals[0]["line"] if len(canonicals) == 1 else None,
                            "stub destination is not the canonical URL",
                            f"{destination} (expected {expected_dest})",
                        )

    # -- 7. B8 QA guard (?qa=1 path guard + qa-banner.js) -------------------
    # Every non-stub content page must ship the QA "test mode" guard:
    #   a) an inline window.goatcounter path() guard that returns null for
    #      ?qa=1 / ?qa=true / ?utm_source=qa, and
    #   b) a <script src="/qa-banner.js"> tag for the visible test-mode banner.
    # Missing either one is a FAIL. The optional no_events flag is a WARN only
    # (never a failure): on main 26 of 30 pages set it at the time of writing.
    b8_violations = 0
    b8_warnings: list[dict] = []
    b8_guard_pages = 0
    b8_banner_pages = 0
    b8_no_events_pages = 0
    for page in content_pages:
        rel = page["rel"]
        scripts = page["parser"].scripts
        guard_script = next(
            (s for s in scripts if not s["src"] and is_qa_path_guard(s["inline"])),
            None,
        )
        if guard_script is None:
            b8_violations += 1
            violations.append(violation(
                "7", rel, None, "missing GoatCounter ?qa=1 path guard",
                "no inline window.goatcounter path() guard returning null for ?qa=1 / ?utm_source=qa",
            ))
        else:
            b8_guard_pages += 1
            if "no_events" in guard_script["inline"]:
                b8_no_events_pages += 1
            else:
                b8_warnings.append({
                    "check": "7", "file": rel, "line": guard_script["line"],
                    "message": "no_events not set (non-blocking)",
                    "detail": "window.goatcounter has no no_events flag; QA visits are still not counted because path() returns null",
                })

        if qa_banner_script(page) is None:
            b8_violations += 1
            violations.append(violation(
                "7", rel, None, "missing qa-banner.js script tag",
                'no <script src="/qa-banner.js"> tag found',
            ))
        else:
            b8_banner_pages += 1

    # -- 8. the 40 URLs of 2026-12-31 stay live, plus self-canonical -----------
    # data/url-baseline-40.txt lists every indexed URL from before the studio
    # redesign. The file is frozen (its SHA-256 is pinned here), so a URL can
    # be added to the site at any time but none of these 40 can move, turn
    # into a redirect, or drop out of the sitemap without failing the gate.
    BASELINE_FILE = "data/url-baseline-40.txt"
    BASELINE_SHA256 = "bcadc3bc18be23076df574b10bbad8c6348b51d63e7ab939695cf4c7f0d8e845"
    sm8_violations = 0
    sitemap_30_canonical_ok = 0
    baseline_raw = (root / BASELINE_FILE).read_bytes() if (root / BASELINE_FILE).exists() else b""
    baseline = baseline_raw.decode("utf-8").split()
    if hashlib.sha256(baseline_raw).hexdigest() != BASELINE_SHA256:
        sm8_violations += 1
        violations.append(violation(
            "8", BASELINE_FILE, None, "URL baseline was changed",
            "this file is frozen; restore it instead of editing it",
        ))
    for loc in sorted(set(baseline) - set(sitemap_locs)):
        sm8_violations += 1
        violations.append(violation(
            "8", sitemap_rel, None, "baseline URL is gone from the sitemap", loc,
        ))
    page_by_rel = {p["rel"]: p for p in pages}
    for loc in sitemap_locs:
        parsed = urlparse(loc)
        candidates = candidates_for_path(parsed.path or "/")
        existing = [c for c in candidates if c in file_set]
        if not existing:
            sm8_violations += 1
            violations.append(violation(
                "8", sitemap_rel, None, "sitemap URL has no HTML file (not HTTP 200)",
                f"{loc} (tried: {', '.join(candidates)})",
            ))
            continue
        rel = existing[0]
        page = page_by_rel.get(rel)
        if page is None or page["kind"] != "page":
            sm8_violations += 1
            violations.append(violation(
                "8", sitemap_rel, None, "sitemap URL is not a real indexable HTML page",
                f"{loc} -> {rel} (kind={page['kind'] if page else 'missing'})",
            ))
            continue
        canonicals = page["parser"].canonicals
        href = canonicals[0]["href"].strip() if len(canonicals) == 1 else None
        if href != loc:
            sm8_violations += 1
            violations.append(violation(
                "8", rel, canonicals[0]["line"] if canonicals else None,
                "sitemap URL canonical mismatch",
                f"sitemap loc {loc} but page canonical={href!r} (count={len(canonicals)})",
            ))
        else:
            sitemap_30_canonical_ok += 1

    # -- 9. shared page parts match partials/ and data/catalog.json --------------
    synced_pages = 0
    catalog = sync_site.load(root)
    for path in sync_site.pages(root):
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        synced_pages += 1
        if sync_site.render(catalog, rel, text) != text:
            violations.append(violation(
                "9", rel, None, "shared parts are out of date", "run: python3 scripts/sync_site.py",
            ))

    # -- Build summary ------------------------------------------------------
    order = {"1": 0, "2": 1, "3": 2, "4": 3, "5": 4, "6": 5, "7": 6, "8": 7, "9": 8}
    violations.sort(key=lambda v: (order.get(v["check"], 9), v["file"], v["line"] or 0, v["message"]))

    failing = {v["check"] for v in violations}
    total_link_checks = total_internal_links + rss_link_count
    checks = [
        {"id": "1", "name": "canonical self-URL",
         "scope": f"{len(content_pages)} pages ({len(real_pages)} indexable + {len(noindex_pages)} noindex)",
         "pass": "1" not in failing},
        {"id": "2", "name": "links/og:url/JSON-LD/RSS -> stub path", "scope": f"{total_link_checks} links", "pass": "2" not in failing},
        {"id": "3", "name": "broken internal links", "scope": f"{total_link_checks} links", "pass": "3" not in failing},
        {"id": "4", "name": "silo cross-links (freelance<->meals non-global)", "scope": f"{silo_pages_checked} pages / {silo_body_links_checked} links", "pass": "4" not in failing},
        {"id": "5", "name": "sitemap.xml consistency", "scope": f"{len(sitemap_locs)} locs", "pass": "5" not in failing},
        {"id": "6", "name": "redirect stub integrity", "scope": f"{len(stubs)} stubs", "pass": "6" not in failing},
        {"id": "7", "name": "B8 QA guard (?qa=1 path guard + qa-banner.js)",
         "scope": f"{len(content_pages)} pages (guard {b8_guard_pages}, banner {b8_banner_pages}, no_events {b8_no_events_pages})",
         "pass": "7" not in failing},
        {"id": "8", "name": "40 baseline URLs live + self-canonical",
         "scope": f"{len(baseline)} baseline / {len(sitemap_locs)} URLs (canonical match {sitemap_30_canonical_ok})",
         "pass": "8" not in failing},
        {"id": "9", "name": "shared header, rail, footer and cards in sync",
         "scope": f"{synced_pages} pages",
         "pass": "9" not in failing},
    ]

    stats = {
        "html_files": len(pages),
        "non_stub_pages": len(real_pages),
        "noindex_pages": len(noindex_pages),
        "content_pages": len(content_pages),
        "redirect_stubs": len(stubs),
        "game_assets": len(assets),
        "game_asset_violations": game_asset_violations,
        "non_html_files": len(non_html),
        "sitemap_locs": len(sitemap_locs),
        "baseline_urls": len(baseline),
        "sitemap_canonical_ok": sitemap_30_canonical_ok,
        "sitemap_check8_violations": sm8_violations,
        "checks": checks,
        "violations": len(violations),
        "canonical_violations": canonical_violations,
        "stub_link_violations": stub_link_violations,
        "broken_link_violations": broken_link_violations,
        "silo_violations": silo_violations,
        "sitemap_violations": sitemap_violations,
        "stub_violations": stub_violations,
        "total_internal_links": total_internal_links,
        "rss_link_count": rss_link_count,
        "total_link_checks": total_link_checks,
        "silo_pages_checked": silo_pages_checked,
        "silo_body_links_checked": silo_body_links_checked,
        "b8_violations": b8_violations,
        "b8_guard_pages": b8_guard_pages,
        "b8_banner_pages": b8_banner_pages,
        "b8_no_events_pages": b8_no_events_pages,
        "warnings": b8_warnings,
    }
    return violations, checks, stats


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def print_report(root: Path, violations: list[dict], checks: list[dict], stats: dict) -> None:
    title = "yoolab-tools QA gate (static)"
    print(f"{title}")
    print(f"root: {root}")
    print(
        f"HTML files: {stats['html_files']} "
        f"({stats['non_stub_pages']} pages, {stats.get('noindex_pages', 0)} noindex pages, "
        f"{stats['redirect_stubs']} redirect stubs, {stats.get('game_assets', 0)} game assets, "
        f"{stats['non_html_files']} non-HTML ignored)"
    )
    print()

    if violations:
        print(f"VIOLATIONS ({len(violations)}):")
        for v in violations:
            loc = f"{v['file']}:{v['line']}" if v["line"] else v["file"]
            print(f"  FAIL [{v['check']}] {v['message']} — {loc}")
            print(f"       {v['detail']}")
        print()

    warnings = stats.get("warnings") or []
    if warnings:
        print(f"WARNINGS ({len(warnings)} — non-blocking):")
        for w in warnings:
            loc = f"{w['file']}:{w['line']}" if w.get("line") else w["file"]
            print(f"  WARN [{w['check']}] {w['message']} — {loc}")
        print()

    headers = ("#", "CHECK", "SCOPE", "RESULT")
    rows = [(c["id"], c["name"], c["scope"], "PASS" if c["pass"] else "FAIL") for c in checks]
    widths = [max(len(headers[i]), *(len(r[i]) for r in rows)) for i in range(4)]
    border = "+" + "+".join("-" * (w + 2) for w in widths) + "+"

    def fmt(row: tuple[str, ...]) -> str:
        return "| " + " | ".join(row[i].ljust(widths[i]) for i in range(4)) + " |"

    print(border)
    print(fmt(headers))
    print(border)
    for row in rows:
        print(fmt(row))
    print(border)
    print()

    if violations:
        print(f"RESULT: FAIL — {len(violations)} violation(s) across {len({v['check'] for v in violations})} check(s)")
    else:
        print(f"RESULT: PASS — all {len(checks)} checks passed, 0 violations")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Static QA gate for yoolab-tools.")
    ap.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parent.parent),
        help="Repository root (default: parent directory of scripts/)",
    )
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: root directory not found: {root}", file=sys.stderr)
        return 2

    violations, checks, stats = run_checks(root)
    print_report(root, violations, checks, stats)
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
