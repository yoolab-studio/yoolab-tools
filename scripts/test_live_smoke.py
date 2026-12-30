#!/usr/bin/env python3
"""Offline tests for scripts/live_smoke.py (no network needed).

Run from the repository root:

    python3 scripts/test_live_smoke.py

A fake fetch() stands in for the HTTP call so the retry rules (5xx / network
error retried once, 4xx never retried), the ?qa=1 URL building, the final-URL
check and the HTML body-marker check can be checked deterministically.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
sys.dont_write_bytecode = True  # keep the checkout free of __pycache__

import live_smoke  # noqa: E402

SITEMAP_XML = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://yoolabstudio.com/</loc></url>
  <url><loc>https://yoolabstudio.com/tools/freelance/hourly-rate/</loc></url>
</urlset>
"""

PAGE = b"<!doctype html><html><head><title>Tool | YooLab</title></head><body>ok</body></html>"
QA_PAGE_URL = "https://yoolabstudio.com/tools/freelance/hourly-rate/?qa=1"


def page_with_canonical(canonical: str) -> bytes:
    return ('<!doctype html><html><head><title>Tool | YooLab</title>'
            f'<link rel="canonical" href="{canonical}"></head><body>ok</body></html>').encode()


class FakeResponse:
    """Sequence of (status, body, final_url, error) tuples returned by a fake fetch."""

    def __init__(self, *responses: tuple[int | None, bytes, str, str]) -> None:
        self.responses = list(responses)
        self.calls: list[str] = []

    def __call__(self, url: str, timeout: float):
        self.calls.append(url)
        if not self.responses:
            raise AssertionError(f"unexpected extra fetch: {url}")
        return self.responses.pop(0)


class QaUrlTests(unittest.TestCase):
    def test_appends_qa_1(self) -> None:
        self.assertEqual(live_smoke.qa_url("https://yoolabstudio.com/tools/freelance/hourly-rate/"),
                         "https://yoolabstudio.com/tools/freelance/hourly-rate/?qa=1")
        self.assertEqual(live_smoke.qa_url("https://yoolabstudio.com/"), "https://yoolabstudio.com/?qa=1")

    def test_existing_query_uses_ampersand(self) -> None:
        self.assertEqual(live_smoke.qa_url("https://yoolabstudio.com/x/?a=1"),
                         "https://yoolabstudio.com/x/?a=1&qa=1")

    def test_same_url_compares_scheme_host_path_query(self) -> None:
        self.assertTrue(live_smoke.same_url(QA_PAGE_URL, QA_PAGE_URL))
        self.assertFalse(live_smoke.same_url(QA_PAGE_URL, "https://yoolabstudio.com/tools/freelance/hourly-rate/"))
        self.assertFalse(live_smoke.same_url(QA_PAGE_URL, "https://yoolabstudio.com/tools/freelance/1099-checker/?qa=1"))


class SitemapTests(unittest.TestCase):
    def test_parse_sitemap_namespace_agnostic(self) -> None:
        urls = live_smoke.parse_sitemap(SITEMAP_XML)
        self.assertEqual(urls, ["https://yoolabstudio.com/",
                                "https://yoolabstudio.com/tools/freelance/hourly-rate/"])

    def test_parse_sitemap_no_namespace(self) -> None:
        xml = "<urlset><url><loc>https://yoolabstudio.com/a/</loc></url></urlset>"
        self.assertEqual(live_smoke.parse_sitemap(xml), ["https://yoolabstudio.com/a/"])


class RetryTests(unittest.TestCase):
    def test_200_first_try(self) -> None:
        fetch = FakeResponse((200, b"ok", "https://x/", ""))
        res = live_smoke.request_with_retry("https://x/", 5, 0, fetch=fetch)
        self.assertTrue(res["ok"])
        self.assertEqual(res["attempts"], 1)
        self.assertEqual(len(fetch.calls), 1)

    def test_5xx_retried_once_then_200(self) -> None:
        fetch = FakeResponse((503, b"", "https://x/", "HTTP 503"), (200, b"ok", "https://x/", ""))
        res = live_smoke.request_with_retry("https://x/", 5, 0, fetch=fetch)
        self.assertTrue(res["ok"])
        self.assertEqual(res["attempts"], 2)
        self.assertEqual(res["history"], ["503", "200"])
        self.assertEqual(len(fetch.calls), 2)

    def test_5xx_twice_fails(self) -> None:
        fetch = FakeResponse((502, b"", "https://x/", "HTTP 502"), (500, b"", "https://x/", "HTTP 500"))
        res = live_smoke.request_with_retry("https://x/", 5, 0, fetch=fetch)
        self.assertFalse(res["ok"])
        self.assertEqual(res["attempts"], 2)
        self.assertEqual(res["history"], ["502", "500"])
        self.assertIn("500", res["reason"])

    def test_4xx_is_not_retried(self) -> None:
        fetch = FakeResponse((404, b"", "https://x/", "HTTP 404 Not Found"))
        res = live_smoke.request_with_retry("https://x/", 5, 0, fetch=fetch)
        self.assertFalse(res["ok"])
        self.assertEqual(res["attempts"], 1)
        self.assertEqual(len(fetch.calls), 1)
        self.assertIn("404", res["reason"])

    def test_network_error_retried_once(self) -> None:
        fetch = FakeResponse((None, b"", "https://x/", "URLError: timed out"), (200, b"ok", "https://x/", ""))
        res = live_smoke.request_with_retry("https://x/", 5, 0, fetch=fetch)
        self.assertTrue(res["ok"])
        self.assertEqual(res["attempts"], 2)
        self.assertEqual(res["history"], ["URLError: timed out", "200"])

    def test_network_error_twice_fails(self) -> None:
        fetch = FakeResponse((None, b"", "https://x/", "URLError: reset"), (None, b"", "https://x/", "URLError: reset"))
        res = live_smoke.request_with_retry("https://x/", 5, 0, fetch=fetch)
        self.assertFalse(res["ok"])
        self.assertEqual(res["attempts"], 2)
        self.assertIn("URLError", res["reason"])


class ContentValidationTests(unittest.TestCase):
    def test_200_with_final_url_and_markers_passes(self) -> None:
        fetch = FakeResponse((200, PAGE, QA_PAGE_URL, ""))
        res = live_smoke.smoke_url(QA_PAGE_URL, 5, 0, fetch=fetch)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["reason"], "")

    def test_redirect_to_other_url_fails_without_retry(self) -> None:
        # e.g. 200 after following a redirect to a different path (or the ?qa=1 dropped)
        fetch = FakeResponse((200, PAGE, "https://yoolabstudio.com/tools/freelance/1099-checker/?qa=1", ""))
        res = live_smoke.smoke_url(QA_PAGE_URL, 5, 0, fetch=fetch)
        self.assertFalse(res["ok"])
        self.assertEqual(res["attempts"], 1)
        self.assertIn("unexpected final URL", res["reason"])

    def test_redirect_that_drops_qa_query_fails(self) -> None:
        fetch = FakeResponse((200, PAGE, "https://yoolabstudio.com/tools/freelance/hourly-rate/", ""))
        res = live_smoke.smoke_url(QA_PAGE_URL, 5, 0, fetch=fetch)
        self.assertFalse(res["ok"])
        self.assertIn("unexpected final URL", res["reason"])

    def test_missing_title_marker_fails(self) -> None:
        fetch = FakeResponse((200, b"<html><body>hi</body></html>", QA_PAGE_URL, ""))
        res = live_smoke.smoke_url(QA_PAGE_URL, 5, 0, fetch=fetch)
        self.assertFalse(res["ok"])
        self.assertEqual(res["reason"], "body missing <title")

    def test_missing_closing_html_marker_fails(self) -> None:
        fetch = FakeResponse((200, b"<!doctype html><html><head><title>x</title></head><body>hi", QA_PAGE_URL, ""))
        res = live_smoke.smoke_url(QA_PAGE_URL, 5, 0, fetch=fetch)
        self.assertFalse(res["ok"])
        self.assertEqual(res["reason"], "body missing </html>")

    def test_markers_are_case_insensitive(self) -> None:
        page = b"<!DOCTYPE HTML><HTML><HEAD><TITLE>x</TITLE></HEAD><BODY>ok</BODY></HTML>"
        fetch = FakeResponse((200, page, QA_PAGE_URL, ""))
        res = live_smoke.smoke_url(QA_PAGE_URL, 5, 0, fetch=fetch)
        self.assertTrue(res["ok"], res)

    def test_canonical_ok_when_expected_matches(self) -> None:
        body = page_with_canonical("https://yoolabstudio.com/tools/freelance/hourly-rate/")
        fetch = FakeResponse((200, body, QA_PAGE_URL, ""))
        res = live_smoke.smoke_url(QA_PAGE_URL, 5, 0, fetch=fetch,
                                   expected_canonical="https://yoolabstudio.com/tools/freelance/hourly-rate/")
        self.assertTrue(res["ok"], res)

    def test_missing_canonical_fails_when_expected(self) -> None:
        fetch = FakeResponse((200, PAGE, QA_PAGE_URL, ""))
        res = live_smoke.smoke_url(QA_PAGE_URL, 5, 0, fetch=fetch,
                                   expected_canonical="https://yoolabstudio.com/tools/freelance/hourly-rate/")
        self.assertFalse(res["ok"])
        self.assertIn("canonical mismatch", res["reason"])

    def test_5xx_retry_then_valid_200_passes(self) -> None:
        fetch = FakeResponse((503, b"", QA_PAGE_URL, "HTTP 503"), (200, PAGE, QA_PAGE_URL, ""))
        res = live_smoke.smoke_url(QA_PAGE_URL, 5, 0, fetch=fetch)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["attempts"], 2)


class RunSmokeTests(unittest.TestCase):
    def test_run_smoke_attaches_qa_and_flags_one_failure(self) -> None:
        fetch = FakeResponse(
            (200, page_with_canonical("https://yoolabstudio.com/"), "https://yoolabstudio.com/?qa=1", ""),
            (404, b"", "https://yoolabstudio.com/tools/freelance/hourly-rate/?qa=1", "HTTP 404 Not Found"),
        )
        urls = ["https://yoolabstudio.com/", "https://yoolabstudio.com/tools/freelance/hourly-rate/"]
        results = live_smoke.run_smoke(urls, 5, 0, fetch=fetch)
        self.assertEqual(fetch.calls, [u + "?qa=1" for u in urls])
        self.assertEqual([r["ok"] for r in results], [True, False])
        self.assertEqual([r["status"] for r in results], [200, 404])
        self.assertIn("404", results[1]["reason"])
        self.assertNotIn("body", results[0])

    def test_run_smoke_fails_when_canonical_does_not_match_sitemap_url(self) -> None:
        fetch = FakeResponse(
            (200, page_with_canonical("https://yoolabstudio.com/wrong/"),
             "https://yoolabstudio.com/tools/freelance/hourly-rate/?qa=1", ""),
        )
        urls = ["https://yoolabstudio.com/tools/freelance/hourly-rate/"]
        results = live_smoke.run_smoke(urls, 5, 0, fetch=fetch)
        self.assertFalse(results[0]["ok"])
        self.assertIn("canonical mismatch", results[0]["reason"])
        self.assertEqual(results[0]["attempts"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
