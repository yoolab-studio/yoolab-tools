#!/usr/bin/env python3
"""Offline tests for scripts/live_smoke.py (no network needed).

Run from the repository root:

    python3 scripts/test_live_smoke.py

A fake fetch() stands in for the HTTP call so the retry rules (5xx / network
error retried once, 4xx never retried) and the ?qa=1 URL building can be
checked deterministically.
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


class FakeResponse:
    """Sequence of (status, body, error) tuples returned by a fake fetch."""

    def __init__(self, *responses: tuple[int | None, bytes, str]) -> None:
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
        fetch = FakeResponse((200, b"ok", ""))
        res = live_smoke.fetch_with_retry("https://x/", 5, 0, fetch=fetch)
        self.assertTrue(res["ok"])
        self.assertEqual(res["attempts"], 1)
        self.assertEqual(len(fetch.calls), 1)

    def test_5xx_retried_once_then_200(self) -> None:
        fetch = FakeResponse((503, b"", "HTTP 503"), (200, b"ok", ""))
        res = live_smoke.fetch_with_retry("https://x/", 5, 0, fetch=fetch)
        self.assertTrue(res["ok"])
        self.assertEqual(res["attempts"], 2)
        self.assertEqual(res["history"], ["503", "200"])
        self.assertEqual(len(fetch.calls), 2)

    def test_5xx_twice_fails(self) -> None:
        fetch = FakeResponse((502, b"", "HTTP 502"), (500, b"", "HTTP 500"))
        res = live_smoke.fetch_with_retry("https://x/", 5, 0, fetch=fetch)
        self.assertFalse(res["ok"])
        self.assertEqual(res["attempts"], 2)
        self.assertEqual(res["history"], ["502", "500"])

    def test_4xx_is_not_retried(self) -> None:
        fetch = FakeResponse((404, b"", "HTTP 404"))
        res = live_smoke.fetch_with_retry("https://x/", 5, 0, fetch=fetch)
        self.assertFalse(res["ok"])
        self.assertEqual(res["attempts"], 1)
        self.assertEqual(len(fetch.calls), 1)

    def test_network_error_retried_once(self) -> None:
        fetch = FakeResponse((None, b"", "URLError: timed out"), (200, b"ok", ""))
        res = live_smoke.fetch_with_retry("https://x/", 5, 0, fetch=fetch)
        self.assertTrue(res["ok"])
        self.assertEqual(res["attempts"], 2)
        self.assertEqual(res["history"], ["URLError: timed out", "200"])

    def test_network_error_twice_fails(self) -> None:
        fetch = FakeResponse((None, b"", "URLError: reset"), (None, b"", "URLError: reset"))
        res = live_smoke.fetch_with_retry("https://x/", 5, 0, fetch=fetch)
        self.assertFalse(res["ok"])
        self.assertEqual(res["attempts"], 2)


class RunSmokeTests(unittest.TestCase):
    def test_run_smoke_attaches_qa_and_flags_one_failure(self) -> None:
        fetch = FakeResponse(
            (200, b"ok", ""),                                  # / -> /?qa=1
            (404, b"", "HTTP 404"),                            # /tools/freelance/hourly-rate/ -> ?qa=1
        )
        urls = ["https://yoolabstudio.com/", "https://yoolabstudio.com/tools/freelance/hourly-rate/"]
        results = live_smoke.run_smoke(urls, 5, 0, fetch=fetch)
        self.assertEqual(fetch.calls, [u + "?qa=1" for u in urls])
        self.assertEqual([r["ok"] for r in results], [True, False])
        self.assertEqual([r["status"] for r in results], [200, 404])
        self.assertNotIn("body", results[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
