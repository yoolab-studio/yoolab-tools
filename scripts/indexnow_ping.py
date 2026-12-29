#!/usr/bin/env python3
"""Tell IndexNow (Bing and the other engines that share it) which pages changed in a push.

Usage:  python3 scripts/indexnow_ping.py <before-sha> <after-sha> [--dry-run]

Only pages that are listed in sitemap.xml are sent, so redirect stubs are skipped.
The key is public by design: IndexNow reads it from /<key>.txt on the site.
"""
import json, re, subprocess, sys, urllib.request
from pathlib import Path

HOST = 'yoolabstudio.com'
KEY = 'ecd131867d18ed5fe8214acd7a446e65'
ENDPOINT = 'https://api.indexnow.org/indexnow'
ROOT = Path(__file__).resolve().parent.parent


def changed_files(before, after):
    if not before or set(before) == {'0'}:                      # first push of a branch has no "before"
        before = after + '~1'
    out = subprocess.run(['git', 'diff', '--name-only', before, after], capture_output=True, text=True, cwd=ROOT)
    if out.returncode:
        out = subprocess.run(['git', 'diff', '--name-only', after + '~1', after], capture_output=True, text=True, cwd=ROOT)
    return [line.strip() for line in out.stdout.splitlines() if line.strip()]


def page_url(path):
    if path == 'index.html':
        return f'https://{HOST}/'
    if path.endswith('/index.html'):
        return f'https://{HOST}/' + path[:-len('index.html')]
    return None


def urls_to_send(files):
    listed = set(re.findall(r'<loc>(.*?)</loc>', (ROOT / 'sitemap.xml').read_text(encoding='utf-8')))
    urls = [u for u in (page_url(f) for f in files) if u in listed]
    return sorted(set(urls))


def main(argv):
    dry = '--dry-run' in argv
    args = [a for a in argv if not a.startswith('--')]
    if len(args) != 2:
        print(__doc__); return 2
    urls = urls_to_send(changed_files(*args))
    if not urls:
        print('IndexNow: no sitemap pages changed, nothing to send.'); return 0
    body = {'host': HOST, 'key': KEY, 'keyLocation': f'https://{HOST}/{KEY}.txt', 'urlList': urls}
    print('IndexNow: %d page(s)' % len(urls)); [print('  ' + u) for u in urls]
    if dry:
        return 0
    req = urllib.request.Request(ENDPOINT, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json; charset=utf-8'})
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            print('IndexNow: HTTP', res.status)                 # 200 or 202 means accepted
    except Exception as err:                                    # never fail the deploy because of a ping
        print('IndexNow: request failed:', err)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
