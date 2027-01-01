#!/usr/bin/env python3
"""Tests for the static QA gate (scripts/qa_check.py), check 7 (B8 QA guard).

Run from the repository root:

    python3 scripts/test_qa_check.py

The baseline test runs the gate on the real checkout. The negative-fixture
tests copy the checkout to a temporary directory, break one page on purpose
(remove the GoatCounter ?qa=1 path guard, remove the qa-banner.js script tag,
or drop no_events) and assert that check 7 fails exactly as intended. Nothing
in the real checkout is modified; the temporary copies are deleted afterwards.
"""

from __future__ import annotations

import contextlib
import io
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))
sys.dont_write_bytecode = True  # keep the checkout free of __pycache__

import qa_check  # noqa: E402

GUARD_RE = re.compile(r"<script>\s*window\.goatcounter\s*=.*?</script>", re.S)
BANNER_RE = re.compile(r"<script[^>]*\bsrc=[\"']/qa-banner\.js[\"'][^>]*>\s*</script>")
NO_EVENTS_RE = re.compile(r",\s*no_events\s*:[^}]*")


def copy_checkout(dest: Path) -> Path:
    """Copy the repository (without .git) into dest and return the copy root."""
    root = dest / "repo"
    shutil.copytree(REPO_ROOT, root, ignore=shutil.ignore_patterns(".git"))
    return root


def pick_page(predicate) -> str:
    """Pick a non-stub content page whose text satisfies predicate."""
    for page in qa_check.parse_pages(REPO_ROOT):
        if page["kind"] == "page" and predicate(page["text"]):
            return page["rel"]
    raise AssertionError("no content page matches the predicate")


def run_gate(root: Path) -> tuple[int, str, list[dict], list[dict], dict]:
    """Run qa_check.main() on root; return (exit_code, stdout, violations, checks, stats)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = qa_check.main(["--root", str(root)])
    violations, checks, stats = qa_check.run_checks(root)
    return code, buf.getvalue(), violations, checks, stats


class BaselineTests(unittest.TestCase):
    def test_baseline_passes_all_checks(self) -> None:
        code, out, violations, checks, stats = run_gate(REPO_ROOT)
        self.assertEqual(code, 0, out)
        self.assertEqual(violations, [])
        self.assertEqual([c["id"] for c in checks], ["1", "2", "3", "4", "5", "6", "7", "8", "9"])
        self.assertTrue(all(c["pass"] for c in checks), checks)
        self.assertIn("RESULT: PASS — all 9 checks passed, 0 violations", out)

    def test_baseline_b8_counts(self) -> None:
        _, _, _, _, stats = run_gate(REPO_ROOT)
        pages = stats["content_pages"]
        self.assertEqual(pages, stats["non_stub_pages"] + stats["noindex_pages"])
        self.assertEqual(stats["b8_guard_pages"], pages)
        self.assertEqual(stats["b8_banner_pages"], pages)
        # no_events is optional: every page without it is a warning, never a violation
        self.assertEqual(len(stats["warnings"]), pages - stats["b8_no_events_pages"])
        self.assertTrue(all(w["check"] == "7" for w in stats["warnings"]))

    def test_redirect_stubs_are_exempt(self) -> None:
        _, _, violations, _, stats = run_gate(REPO_ROOT)
        stubs = {p["rel"] for p in qa_check.parse_pages(REPO_ROOT) if p["kind"] == "stub"}
        self.assertGreater(len(stubs), 0)
        self.assertEqual(stats["redirect_stubs"], len(stubs))
        touched = {v["file"] for v in violations} | {w["file"] for w in stats["warnings"]}
        self.assertEqual(stubs & touched, set())


class SitemapCountAndNoindexTests(unittest.TestCase):
    """Check 8: the 40 pre-redesign URLs stay live and self-canonical.

    New pages may be added freely; none of the 40 may leave the sitemap.
    """

    def test_baseline_40_urls_live_and_canonical(self) -> None:
        code, out, violations, checks, stats = run_gate(REPO_ROOT)
        self.assertEqual(code, 0, out)
        self.assertEqual(stats["baseline_urls"], 40)
        self.assertGreaterEqual(stats["sitemap_locs"], 40)
        self.assertEqual(stats["sitemap_canonical_ok"], stats["sitemap_locs"])
        check8 = next(c for c in checks if c["id"] == "8")
        self.assertTrue(check8["pass"], check8)

    def test_noindex_hubs_are_not_in_sitemap(self) -> None:
        pages = qa_check.parse_pages(REPO_ROOT)
        noindex = {p["rel"] for p in pages if p["kind"] == "noindex"}
        stubs = {p["rel"] for p in pages if p["kind"] == "stub"}
        # the only noindex page is the 404 page
        self.assertEqual(noindex, {"404.html"})
        self.assertEqual(len(stubs), 14)
        sitemap = (REPO_ROOT / "sitemap.xml").read_text(encoding="utf-8")
        for rel in noindex:
            self.assertNotIn(rel, sitemap)
        # makers + party (3R) and trades + learning (4R) hubs are live and listed
        for live in ("tools/makers/", "tools/party/", "tools/makers/wholesale-price-calculator/",
                     "tools/makers/craft-fair-break-even/", "tools/party/presentation-night-ideas/",
                     "tools/trades/", "tools/trades/contractor-job-profit-calculator/",
                     "tools/makers/craft-fair-breakeven-pricing-calculator/",
                     "tools/learning/", "tools/learning/hangul-tracing-worksheet/",
                     "play/", "play/receipt-dodge/"):
            self.assertIn(f"https://yoolabstudio.com/{live}", sitemap)
        # the raw game document is an embedded asset, never a sitemap URL
        self.assertNotIn("https://yoolabstudio.com/play/receipt-dodge/game.html", sitemap)

    def test_dropping_a_baseline_url_fails_check_8(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_checkout(Path(tmp))
            target = root / "sitemap.xml"
            text = target.read_text(encoding="utf-8")
            broken, n = re.subn(r"\s*<url>.*?</url>", "", text, count=1, flags=re.S)
            self.assertEqual(n, 1)
            target.write_text(broken, encoding="utf-8")
            code, out, violations, checks, stats = run_gate(root)
            self.assertEqual(code, 1, out)
            check8 = next(c for c in checks if c["id"] == "8")
            self.assertFalse(check8["pass"])
            self.assertIn("FAIL [8] baseline URL is gone from the sitemap", out)
            self.assertEqual(stats["sitemap_check8_violations"] >= 1, True)

    def test_broken_canonical_fails_check_8(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_checkout(Path(tmp))
            rel = "tools/freelance/hourly-rate/index.html"
            target = root / rel
            text = target.read_text(encoding="utf-8")
            broken, n = re.subn(r'<link rel="canonical" href="[^"]+">',
                                '<link rel="canonical" href="https://yoolabstudio.com/wrong/">', text, count=1)
            self.assertEqual(n, 1)
            target.write_text(broken, encoding="utf-8")
            code, out, violations, checks, stats = run_gate(root)
            self.assertEqual(code, 1, out)
            check8 = next(c for c in checks if c["id"] == "8")
            self.assertFalse(check8["pass"])
            self.assertIn("FAIL [8] sitemap URL canonical mismatch", out)
            self.assertEqual(stats["sitemap_canonical_ok"], stats["sitemap_locs"] - 1)


class GameAssetTests(unittest.TestCase):
    """Embedded game assets: play/<slug>/game.html (kind "asset").

    The raw game build is byte-identical to the canonical file (sha256 kept),
    so it has no canonical, no site chrome and no GoatCounter guard. The gate
    classifies it as "asset": exempt from the content-page checks, never listed
    in sitemap.xml, and only allowed when its sibling wrapper page embeds it in
    an iframe (check 3).
    """

    ASSET = "play/receipt-dodge/game.html"
    WRAPPER = "play/receipt-dodge/index.html"

    def test_game_asset_is_classified_and_exempt(self) -> None:
        pages = {p["rel"]: p for p in qa_check.parse_pages(REPO_ROOT)}
        self.assertIn(self.ASSET, pages)
        self.assertEqual(pages[self.ASSET]["kind"], "asset")
        self.assertEqual(pages[self.WRAPPER]["kind"], "page")
        code, out, violations, checks, stats = run_gate(REPO_ROOT)
        self.assertEqual(code, 0, out)
        self.assertEqual(stats["game_assets"], 1)
        self.assertEqual(stats["game_asset_violations"], 0)
        self.assertEqual(stats["content_pages"], stats["non_stub_pages"] + stats["noindex_pages"])
        self.assertEqual(stats["content_pages"], 47)
        self.assertEqual(stats["sitemap_locs"], 46)
        touched = {v["file"] for v in violations} | {w["file"] for w in stats["warnings"]}
        self.assertNotIn(self.ASSET, touched)

    def test_unembedded_game_asset_fails_check_3(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_checkout(Path(tmp))
            target = root / self.WRAPPER
            text = target.read_text(encoding="utf-8")
            broken, n = re.subn(r'src="/play/receipt-dodge/game\.html"',
                                'data-game-src="/play/receipt-dodge/game.html"', text, count=1)
            self.assertEqual(n, 1)
            target.write_text(broken, encoding="utf-8")
            code, out, violations, checks, stats = run_gate(root)
            self.assertEqual(code, 1, out)
            self.assertFalse(next(c for c in checks if c["id"] == "3")["pass"])
            self.assertIn(f"FAIL [3] game asset not embedded by its wrapper page — {self.ASSET}", out)
            self.assertEqual(stats["game_asset_violations"], 1)

    def test_missing_game_file_fails_check_3(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_checkout(Path(tmp))
            (root / self.ASSET).unlink()
            code, out, violations, checks, stats = run_gate(root)
            self.assertEqual(code, 1, out)
            self.assertFalse(next(c for c in checks if c["id"] == "3")["pass"])
            self.assertIn("broken internal link", out)


class SharedPartsTests(unittest.TestCase):
    """Check 9: a page whose header was edited by hand fails; sync repairs it."""

    def test_hand_edited_header_fails_check_9_and_sync_repairs_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_checkout(Path(tmp))
            target = root / "tools/meals/unit-price/index.html"
            good = target.read_text(encoding="utf-8")
            broken = good.replace(">Tools</a>", ">Our tools</a>", 1)
            self.assertNotEqual(good, broken)
            target.write_text(broken, encoding="utf-8")
            code, out, violations, checks, stats = run_gate(root)
            self.assertEqual(code, 1, out)
            self.assertIn("FAIL [9] shared parts are out of date", out)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(qa_check.sync_site.main(["--root", str(root)]), 0)
            self.assertEqual(target.read_text(encoding="utf-8"), good)
            self.assertEqual(run_gate(root)[0], 0)


class NegativeFixtureTests(unittest.TestCase):
    def test_missing_path_guard_fails_check_7(self) -> None:
        rel = pick_page(lambda t: bool(GUARD_RE.search(t)) and "qa-banner.js" in t)
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_checkout(Path(tmp))
            target = root / rel
            text = target.read_text(encoding="utf-8")
            broken, n = GUARD_RE.subn("<!-- fixture: GoatCounter path guard removed -->", text, count=1)
            self.assertEqual(n, 1)
            target.write_text(broken, encoding="utf-8")

            code, out, violations, checks, stats = run_gate(root)
            self.assertEqual(code, 1, out)
            self.assertEqual(len(violations), 1, violations)
            self.assertIn("RESULT: FAIL", out)
            self.assertIn(f"FAIL [7] missing GoatCounter ?qa=1 path guard — {rel}", out)
            check7 = [v for v in violations if v["check"] == "7"]
            self.assertEqual([(v["file"], v["message"]) for v in check7],
                             [(rel, "missing GoatCounter ?qa=1 path guard")])
            self.assertFalse(next(c for c in checks if c["id"] == "7")["pass"])
            self.assertEqual(stats["b8_guard_pages"], stats["content_pages"] - 1)

    def test_missing_qa_banner_script_fails_check_7(self) -> None:
        rel = pick_page(lambda t: bool(GUARD_RE.search(t)) and bool(BANNER_RE.search(t)))
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_checkout(Path(tmp))
            target = root / rel
            text = target.read_text(encoding="utf-8")
            broken, n = BANNER_RE.subn("<!-- fixture: qa-banner.js script tag removed -->", text, count=1)
            self.assertEqual(n, 1)
            target.write_text(broken, encoding="utf-8")

            code, out, violations, checks, stats = run_gate(root)
            self.assertEqual(code, 1, out)
            self.assertEqual(len(violations), 1, violations)
            self.assertIn(f"FAIL [7] missing qa-banner.js script tag — {rel}", out)
            check7 = [v for v in violations if v["check"] == "7"]
            self.assertEqual([(v["file"], v["message"]) for v in check7],
                             [(rel, "missing qa-banner.js script tag")])
            self.assertFalse(next(c for c in checks if c["id"] == "7")["pass"])
            self.assertEqual(stats["b8_banner_pages"], stats["content_pages"] - 1)

    def test_missing_no_events_is_warning_only(self) -> None:
        rel = pick_page(lambda t: bool(GUARD_RE.search(t)) and "no_events" in t)
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_checkout(Path(tmp))
            target = root / rel
            text = target.read_text(encoding="utf-8")
            broken, n = NO_EVENTS_RE.subn("", text, count=1)
            self.assertEqual(n, 1)
            self.assertNotIn("no_events", broken)
            target.write_text(broken, encoding="utf-8")

            code, out, violations, checks, stats = run_gate(root)
            self.assertEqual(code, 0, out)
            self.assertEqual(violations, [])
            self.assertTrue(next(c for c in checks if c["id"] == "7")["pass"])
            warned = {w["file"] for w in stats["warnings"]}
            self.assertIn(rel, warned)
            self.assertIn(f"WARN [7] no_events not set (non-blocking) — {rel}:", out)
            self.assertEqual(stats["b8_no_events_pages"], stats["content_pages"] - len(stats["warnings"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
