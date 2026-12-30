#!/usr/bin/env python3
"""Manual live HTTP smoke test for the yoolabstudio.com site.

Fetches the live sitemap, appends the QA flag (?qa=1) to every URL and checks
that each page:
  * answers HTTP 200,
  * is served from the requested URL (no redirect to another path),
  * returns an HTML document (a <title> tag and a closing </html>), and
  * carries <link rel="canonical"> equal to its own sitemap URL (CI 200 +
    canonical gate, 2R 2026-12-30).

It is deliberately NOT part of the PR gate (.github/workflows/qa-gate.yml
stays static and network-free); it runs only from the manual "Live smoke"
workflow (.github/workflows/live-smoke.yml) or by hand:

    python3 scripts/live_smoke.py

Transient failures (HTTP 5xx, or a network error/timeout) are retried once.
An HTTP 4xx, a wrong final URL, a missing body marker, or a second failure is
a FAIL: the script prints every URL's result, the failures with their reasons
and exits 1. Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

DEFAULT_BASE_URL = "https://yoolabstudio.com"
USER_AGENT = "YooLab-live-smoke/1.0 (+https://yoolabstudio.com)"
MAX_ATTEMPTS = 2  # first try + one retry
BODY_LIMIT = 1 << 20  # 1 MiB is plenty for the sitemap and a 200 page
BODY_MARKERS = ("<title", "</html>")  # required, case-insensitive
CANONICAL_TAG_RE = re.compile(r"<link\b[^>]*\brel=[\"']canonical[\"'][^>]*>", re.I)
HREF_ATTR_RE = re.compile(r"\bhref=[\"']([^\"']+)[\"']", re.I)


def qa_url(url: str) -> str:
    """Append ?qa=1 (or &qa=1 when the URL already has a query) to a URL."""
    return f"{url}{'&' if '?' in url else '?'}qa=1"


def same_url(requested: str, final: str) -> bool:
    """True when final is the same scheme/host/path/query as requested."""
    a, b = urlparse(requested), urlparse(final)
    return (
        a.scheme.lower() == b.scheme.lower()
        and (a.hostname or "").lower() == (b.hostname or "").lower()
        and a.path == b.path
        and a.query == b.query
    )


def parse_sitemap(xml_text: str) -> list[str]:
    """Return every <loc> URL in a sitemap XML document (namespace-agnostic)."""
    root = ET.fromstring(xml_text)
    urls: list[str] = []
    for element in root.iter():
        if element.tag.rsplit("}", 1)[-1] == "loc" and element.text and element.text.strip():
            urls.append(element.text.strip())
    return urls


def fetch_once(url: str, timeout: float) -> tuple[int | None, bytes, str, str]:
    """One GET. Returns (status, body, final_url, error); status is None on transport error."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read(BODY_LIMIT)
            return response.status, body, response.geturl(), ""
    except urllib.error.HTTPError as exc:
        return exc.code, b"", exc.geturl() or url, f"HTTP {exc.code} {exc.reason}"
    except Exception as exc:  # URLError, timeout, connection reset, ...
        return None, b"", url, f"{type(exc).__name__}: {exc}"


def request_with_retry(url: str, timeout: float, retry_delay: float, fetch=fetch_once) -> dict:
    """GET a URL and retry once on a transient failure (5xx or network error).

    A 4xx is final and is not retried. ok is True only for HTTP 200.
    """
    attempts = 0
    history: list[str] = []
    while True:
        attempts += 1
        status, body, final_url, error = fetch(url, timeout)
        history.append(str(status) if status is not None else error)
        transient = status is None or 500 <= status <= 599
        if not transient or attempts >= MAX_ATTEMPTS:
            reason = "" if status == 200 else (error or f"HTTP {status}")
            return {
                "url": url, "ok": status == 200, "status": status, "body": body,
                "final_url": final_url, "bytes": len(body), "reason": reason,
                "attempts": attempts, "history": history,
            }
        if retry_delay:
            time.sleep(retry_delay)


def extract_canonical(body: bytes) -> str | None:
    """Return the href of the first <link rel="canonical"> tag, or None."""
    text = body.decode("utf-8", "replace")
    for tag in CANONICAL_TAG_RE.findall(text):
        match = HREF_ATTR_RE.search(tag)
        if match:
            return match.group(1).strip()
    return None


def content_problem(requested_url: str, body: bytes, final_url: str,
                    expected_canonical: str | None = None) -> str:
    """Return why a 200 response is not the expected page, or '' when it is."""
    if not same_url(requested_url, final_url):
        return f"unexpected final URL {final_url}"
    text = body.decode("utf-8", "replace").lower()
    for marker in BODY_MARKERS:
        if marker not in text:
            return f"body missing {marker}"
    if expected_canonical is not None:
        canonical = extract_canonical(body)
        if canonical != expected_canonical:
            return f"canonical mismatch: got {canonical!r}, expected {expected_canonical!r}"
    return ""


def smoke_url(url: str, timeout: float, retry_delay: float, fetch=fetch_once,
              expected_canonical: str | None = None) -> dict:
    """Smoke one URL: HTTP 200, same final URL, HTML body markers, canonical."""
    result = request_with_retry(url, timeout, retry_delay, fetch)
    if result["ok"]:
        problem = content_problem(url, result["body"], result["final_url"], expected_canonical)
        if problem:
            result["ok"] = False
            result["reason"] = problem
    return result


def run_smoke(urls: list[str], timeout: float, retry_delay: float, fetch=fetch_once) -> list[dict]:
    """Smoke every URL with ?qa=1 attached; return one result dict per URL."""
    results: list[dict] = []
    for url in urls:
        result = smoke_url(qa_url(url), timeout, retry_delay, fetch=fetch, expected_canonical=url)
        result.pop("body", None)
        results.append(result)
    return results


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Live ?qa=1 HTTP 200 smoke for yoolabstudio.com.")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL, help=f"Site base URL (default: {DEFAULT_BASE_URL})")
    ap.add_argument("--sitemap", default=None, help="Sitemap URL (default: <base-url>/sitemap.xml)")
    ap.add_argument("--timeout", type=float, default=20.0, help="Per-request timeout in seconds (default: 20)")
    ap.add_argument("--retry-delay", type=float, default=3.0, help="Seconds to wait before the single retry (default: 3)")
    args = ap.parse_args(argv)

    sitemap_url = args.sitemap or args.base_url.rstrip("/") + "/sitemap.xml"
    print(f"live smoke: sitemap {sitemap_url}")

    sitemap_result = request_with_retry(sitemap_url, args.timeout, args.retry_delay)
    if not sitemap_result["ok"]:
        print(f"  FAIL sitemap: {sitemap_url} -> {sitemap_result['reason']} (attempts={sitemap_result['attempts']}, history={sitemap_result['history']})")
        print("RESULT: FAIL — could not load the live sitemap")
        return 1

    try:
        urls = parse_sitemap(sitemap_result["body"].decode("utf-8", "replace"))
    except ET.ParseError as exc:
        print(f"  FAIL sitemap XML parse error: {exc}")
        print("RESULT: FAIL — live sitemap is not valid XML")
        return 1
    if not urls:
        print("  FAIL sitemap has no <loc> URLs")
        print("RESULT: FAIL — live sitemap is empty")
        return 1

    retry_note = f" (retried: {' -> '.join(sitemap_result['history'])})" if sitemap_result["attempts"] > 1 else ""
    print(f"  sitemap OK: {len(urls)} URLs{retry_note}")

    results = run_smoke(urls, args.timeout, args.retry_delay)
    for res in results:
        if res["ok"]:
            retry_note = f" (retried: {' -> '.join(res['history'])})" if res["attempts"] > 1 else ""
            print(f"  PASS {res['url']} -> 200, final URL OK, <title>+</html> + canonical OK, {res['bytes']} B{retry_note}")
        else:
            print(
                f"  FAIL {res['url']} -> {res['reason']} "
                f"(attempts={res['attempts']}, history={res['history']})"
            )

    failed = [r for r in results if not r["ok"]]
    retried = [r for r in results if r["attempts"] > 1]
    print()
    print(
        f"checked {len(results)} URLs: {len(results) - len(failed)} PASS, "
        f"{len(failed)} FAIL (retried once: {len(retried)})"
    )
    if failed:
        print("RESULT: FAIL")
        for res in failed:
            print(f"  - {res['url']} | reason={res['reason']} | history={res['history']}")
        return 1
    print("RESULT: PASS — every sitemap URL answered HTTP 200 with ?qa=1 (final URL + HTML markers + self-canonical OK)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
