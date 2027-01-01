#!/usr/bin/env python3
"""Fill the shared parts of every page from partials/ and data/catalog.json.

    python3 scripts/sync_site.py           rewrite the pages in place
    python3 scripts/sync_site.py --check   change nothing, exit 1 if a page is stale

The site stays plain HTML on GitHub Pages: this script is run by hand (or by
an agent) before a commit, and CI runs --check. Python standard library only.

What it owns, on every page that is not a redirect stub:
  <!-- yl:head --> ... <!-- /yl:head -->        partials/head.html
  <header class="site-header">...</header>      partials/header.html
  <aside class="site-rail">...</aside>          partials/rail-tax.html or rail-general.html
  <footer class="site-footer">...</footer>      partials/footer.html
  <!-- yl:cards ... --> ... <!-- /yl:cards -->  picture cards (options below)
  <!-- yl:count tools --> 29 <!-- /yl:count --> live item count of a tab or group
  <!-- yl:next --> ... <!-- /yl:next -->        the two-step Next block on a tool page
  <!-- yl:related --> ... <!-- /yl:related --> the Related tools & guides section (tools, hubs)
  <!-- yl:folders --> ... <!-- /yl:folders -->  one large folder per live tab (home page)
  <script ... data-yl="itemlist:tools">         JSON-LD ItemList of a tab or group

Card options: tab= group= topic= ids=a,b,c limit=6 cols=4 brief=1 (hide the line on phones)
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://yoolabstudio.com"
ICONS = {
    "tools": '<rect x="4" y="2.5" width="12" height="15" rx="2.4"/><path d="M7 6h6M7 10h.01M10 10h.01M13 10h.01M7 13.5h.01M10 13.5h.01M13 13.5h.01"/>',
    "play": '<path d="M6.2 5.5h7.6c2.4 0 3.700 2.300 4 5 .3 2.600-.2 4.200-1.700 4.200-1.300 0-1.800-1.700-3.100-1.700H7c-1.300 0-1.800 1.700-3.100 1.700-1.500 0-2-1.600-1.700-4.200.3-2.700 1.600-5 4-5zM6.700 8v3M5.200 9.500h3M13 8.500h.01M14.700 10.500h.01"/>',
    "books": '<path d="M10 5C8.200 3.700 5.500 3.300 2.500 3.500v11.700c3-.2 5.700.2 7.500 1.500 1.800-1.300 4.500-1.700 7.500-1.500V3.500c-3-.2-5.700.2-7.500 1.500zM10 5v11.700"/>',
    "templates": '<path d="M5 2.500h7l3.500 3.500v11.500H5zM12 2.500V6h3.500M7.500 10.500l1.300 1.300 2.700-2.900M7.500 14.700h5"/>',
}


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def load(root: Path) -> dict:
    cat = json.loads((root / "data/catalog.json").read_text(encoding="utf-8"))
    cat["by_id"] = {i["id"]: i for i in cat["items"]}
    cat["live_tabs"] = [t for t in cat["tabs"] if t["live"]]
    live = {t["id"] for t in cat["live_tabs"]}
    if len(cat["by_id"]) != len(cat["items"]):
        raise SystemExit("catalog: duplicate item id")
    for item in cat["items"]:
        if item["tab"] not in live:
            raise SystemExit(f"catalog: {item['id']} sits in a tab that is not live")
        for ref in item.get("next", []):
            if ref not in cat["by_id"]:
                raise SystemExit(f"catalog: {item['id']} points to unknown item {ref}")
        if not (root / item["art"].lstrip("/")).exists():
            raise SystemExit(f"catalog: missing picture {item['art']}")
    # Related tools & guides matrix (4R): every ref must be a live internal page,
    # never an external URL, never the page itself and never across the freelance<->meals silo.
    labels = cat.get("related_labels", {})
    valid_paths = {i["href"] for i in cat["items"] if i["href"].startswith("/") and i["status"] == "live"}
    valid_paths |= {g["href"] for g in cat["groups"]}
    valid_paths |= {p for p in labels if p != "/"}

    def check_refs(owner: str, refs: list, source: str, self_path: str) -> None:
        for ref in refs:
            if not isinstance(ref, str) or not ref.startswith("/") or ref not in valid_paths:
                raise SystemExit(f"catalog: {owner} related path is not a live internal page: {ref}")
            if ref == self_path:
                raise SystemExit(f"catalog: {owner} related points to itself: {ref}")
            if source.startswith("/tools/freelance/") and ref.startswith("/tools/meals/"):
                raise SystemExit(f"catalog: silo violation {owner} -> {ref}")
            if source.startswith("/tools/meals/") and ref.startswith("/tools/freelance/"):
                raise SystemExit(f"catalog: silo violation {owner} -> {ref}")

    for item in cat["items"]:
        check_refs(item["id"], item.get("related", []), item["href"], item["href"])
        sel = item.get("copy")
        if sel is not None and (not sel.strip() or any(ch in sel for ch in "\"'<>")):
            raise SystemExit(f"catalog: {item['id']} copy selector is not attribute-safe: {sel!r}")
    for hub_path, refs in cat.get("hub_related", {}).items():
        if hub_path not in valid_paths:
            raise SystemExit(f"catalog: hub_related key is not a live page: {hub_path}")
        check_refs("hub " + hub_path, refs, hub_path, hub_path)

    updates = json.loads((root / "data/tax_updates.json").read_text(encoding="utf-8"))["updates"]
    cat["updates"] = updates[:3]
    cat["partials"] = {p.stem: p.read_text(encoding="utf-8").rstrip("\n") for p in (root / "partials").glob("*.html")}
    return cat


def fill(template: str, **values: str) -> str:
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", value)
    if "{{" in template:
        raise SystemExit("unfilled placeholder: " + template[template.index("{{"):][:40])
    return template


def pick(cat: dict, opts: dict) -> list[dict]:
    if "ids" in opts:
        return [cat["by_id"][i] for i in opts["ids"].split(",")]
    out = [i for i in cat["items"] if all(i.get(k) == opts[k] for k in ("tab", "group", "topic") if k in opts)]
    return out[: int(opts["limit"])] if "limit" in opts else out


def link_attrs(item: dict, placement: str) -> str:
    href = item["href"]
    out = f'href="{esc(href)}"'
    if href.startswith("http"):
        out += ' rel="noopener" target="_blank"'
    if item["tab"] in ("books", "templates"):
        out += f' data-cta-tool="{esc(item["id"])}" data-cta-placement="{esc(placement)}" data-cta-campaign="{esc(item["id"])}"'
    return out


def flag(item: dict) -> str:
    if item.get("new"):
        return "<i>New</i>"
    if item["status"] == "soon":
        return '<i class="is-soon">Coming</i>'
    if item["tab"] in ("books", "templates"):
        return '<i class="is-free">Free</i>'
    return ""


def card(item: dict, placement: str = "card", eager: bool = False) -> str:
    load_attr = "" if eager else ' loading="lazy" decoding="async"'
    return (
        f'<li><a class="yl-card" {link_attrs(item, placement)}>'
        f'<img src="{esc(item["art"])}" alt="" width="640" height="400"{load_attr}>'
        f'{flag(item)}<b>{esc(item["title"])}</b><span>{esc(item["line"])}</span></a></li>'
    )


def cards(cat: dict, opts: dict, eager_first: int = 0) -> str:
    css = "yl-cards" + (" yl-cards--brief" if opts.get("brief") else "") + (" yl-cards--four" if opts.get("cols") == "4" else "")
    rows = [card(i, opts.get("place", "card"), n < int(opts.get("eager", 0))) for n, i in enumerate(pick(cat, opts))]
    return f'<ul class="{css}">\n' + "\n".join(rows) + "\n</ul>"


def live_count(cat: dict, key: str) -> int:
    return sum(1 for i in cat["items"] if key in (i["tab"], i.get("group")) and i["status"] == "live")


def folders(cat: dict) -> str:
    rows = []
    for t in cat["live_tabs"]:
        line = t["line"].replace("{n}", str(live_count(cat, t["id"])))
        rows.append(
            f'<li><a class="yl-folder" data-tab="{t["id"]}" href="{t["href"]}"><b>{esc(t["label"])}</b>'
            f'<span><img src="{esc(t["art"])}" alt="" width="640" height="640"><em>{esc(line)}</em></span></a></li>'
        )
    return f'<ul class="yl-folders" data-n="{len(rows)}">\n' + "\n".join(rows) + "\n</ul>"


def next_block(cat: dict, item: dict) -> str:
    topic = next(t for t in cat["topics"] if t["id"] == item["topic"])
    first, *rest = [cat["by_id"][i] for i in item["next"]]
    more = "\n".join(card(i, "next") for i in rest)
    copy_sel = item.get("copy") or "#result, #results, #summary, #answer, #scorecard, #total"
    return (
        '<section class="yl-next" id="yl-next" aria-labelledby="yl-next-title">\n'
        '  <div class="yl-next__step yl-next__step--save">\n'
        '    <p class="yl-next__label"><span aria-hidden="true">1</span>Save your result</p>\n'
        '    <div class="yl-next__keep">'
        '<button class="yl-btn yl-btn--line" type="button" data-yl-print data-yl-event="print">Print or save as PDF</button>'
        f'<button class="yl-btn yl-btn--line" type="button" data-yl-copy-summary data-yl-copy="{esc(copy_sel)}" data-yl-event="copy_summary">Copy summary</button>'
        '<span class="yl-next__status" role="status" aria-live="polite"></span>'
        '<p>Your numbers stay on this device. Copy a summary or save a PDF to keep them.</p></div>\n'
        '  </div>\n'
        '  <div class="yl-next__step yl-next__step--next">\n'
        '    <p class="yl-next__label"><span aria-hidden="true">2</span>Related products &amp; guides</p>\n'
        f'    <h2 id="yl-next-title">{esc(topic["next"])}</h2>\n'
        f'    <div class="yl-next__grid">\n'
        f'      <a class="yl-next__main" {link_attrs(first, "next_" + item["id"])}><img src="{esc(first["art"])}" alt="" width="640" height="400" loading="lazy" decoding="async"><span><b>{esc(first["title"])}</b><span>{esc(first["line"])}</span><em>{esc(first["cta"])}</em></span></a>\n'
        f'      <ul class="yl-cards">\n{more}\n      </ul>\n'
        '    </div>\n'
        '    <p class="yl-next__more"><a href="/books/">Books &amp; guides</a> · <a href="/templates/">Templates</a> · <a href="/tools/">All tools</a></p>\n'
        '  </div>\n'
        '</section>'
    )


def related_info(cat: dict, ref: str) -> tuple[str, str]:
    item = next((i for i in cat["items"] if i["href"] == ref), None)
    if item:
        return item["title"], item["line"]
    for g in cat["groups"]:
        if g["href"] == ref:
            n = live_count(cat, g["id"])
            return g["label"], f"{n} free tool" if n == 1 else f"{n} free tools"
    lab = cat.get("related_labels", {}).get(ref)
    if lab:
        return lab["title"], lab["line"]
    raise SystemExit("related: no label for " + ref)


def related_block(cat: dict, path: str) -> str:
    item = next((i for i in cat["items"] if i["href"] == path), None)
    if item and item.get("related"):
        refs = item["related"]
    elif path in cat.get("hub_related", {}):
        refs = cat["hub_related"][path]
    else:
        return ""
    rows = []
    for ref in refs:
        title, line = related_info(cat, ref)
        rows.append(f'  <li><a href="{esc(ref)}"><b>{esc(title)}</b><span>{esc(line)}</span></a></li>')
    return (
        '<section class="yl-related" aria-labelledby="yl-related-title">\n'
        '  <h2 id="yl-related-title">Related tools &amp; guides</h2>\n'
        '  <ul class="yl-related__list">\n' + "\n".join(rows) + "\n  </ul>\n"
        '</section>'
    )


def item_list(cat: dict, key: str) -> str:
    rows = [i for i in cat["items"] if key in (i["tab"], i.get("group"))]
    data = {
        "@context": "https://schema.org", "@type": "ItemList", "numberOfItems": len(rows),
        "itemListElement": [{"@type": "ListItem", "position": n, "name": i["title"], "url": BASE + i["href"]} for n, i in enumerate(rows, 1)],
    }
    return json.dumps(data, ensure_ascii=False, indent=1)


def next_date(cat: dict, today: str) -> dict:
    return next((d for d in cat["dates"] if d["date"] >= today), cat["dates"][-1])


def render(cat: dict, rel: str, text: str) -> str:
    path = "/" + (rel[: -len("index.html")] if rel.endswith("index.html") else rel)
    parts = path.strip("/").split("/")
    tab = parts[0] if parts[0] in {t["id"] for t in cat["live_tabs"]} else ""
    if path == "/faq/":
        tab = "books"
    P = cat["partials"]

    tabs = []
    for t in cat["live_tabs"]:
        cur = "" if t["id"] != tab else (' aria-current="page"' if path == t["href"] else ' aria-current="true"')
        tabs.append(f'      <a class="yl-tab" data-tab="{t["id"]}" href="{t["href"]}"{cur}><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[t["id"]]}</svg>{t["label"]}</a>')
    header = fill(P["header"], tab_attr=f' data-tab="{tab}"' if tab else "", tabs="\n".join(tabs))

    groups = "\n".join(f'          <li><a href="{g["href"]}">{esc(g["label"])}</a></li>' for g in cat["groups"])
    rooms = []
    for t in cat["live_tabs"]:
        if t["id"] == "tools":
            continue
        rows = "\n".join(f'          <li><a {link_attrs(i, "footer")}>{esc(i["title"])}</a></li>' for i in cat["items"] if i["tab"] == t["id"])
        rooms.append(f'      <div>\n        <h2>{t["label"]}</h2>\n        <ul>\n{rows}\n        </ul>\n      </div>')
    footer = fill(P["footer"], groups=groups, rooms="\n".join(rooms))

    general = path.startswith("/play/") or (path.startswith("/tools/") and len(parts) > 1 and parts[1] != "freelance")
    if general:
        group = parts[1] if parts[0] == "tools" else ""
        slug = parts[-1]
        more = [i for i in cat["items"] if i.get("group") == group and i["id"] != slug][:3] if group else []
        if len(more) < 3:
            more += [t for t in cat["live_tabs"] if t["id"] != tab][: 3 - len(more)]
        rows = "\n".join(f'      <li><a href="{esc(i["href"])}">{esc(i.get("title") or i["label"])}</a></li>' for i in more)
        rail = fill(P["rail-general"], more=rows)
    else:
        d = next_date(cat, cat["updated"])
        day = dt.date.fromisoformat(d["date"])
        ups = "\n".join(f'      <li><a href="{esc(u["href"])}">{esc(u["title"])}</a></li>' for u in cat["updates"])
        link = "" if d["href"] == path else f'    <a href="{esc(d["href"])}">{esc(d["cta"])}</a>\n'
        rail = fill(P["rail-tax"], date_iso=d["date"], date_short=f"{day:%b} {day.day}", date_label=esc(d["label"]), date_link=link, updates=ups)

    def swap(pattern: str, repl: str, body: str) -> str:
        return re.sub(pattern, lambda _m: repl, body, count=1, flags=re.S)

    text = swap(r"<!-- yl:head -->.*?<!-- /yl:head -->", "<!-- yl:head -->\n" + P["head"] + "\n<!-- /yl:head -->", text)
    text = swap(r'<header class="site-header".*?</header>', header, text)
    text = swap(r'<aside class="site-rail".*?</aside>', rail, text)
    text = swap(r'<footer class="site-footer".*?</footer>', footer, text)

    def cards_block(m: re.Match) -> str:
        opts = dict(p.split("=", 1) for p in m.group(1).split())
        return f"<!-- yl:cards {m.group(1).strip()} -->\n{cards(cat, opts)}\n<!-- /yl:cards -->"

    text = re.sub(r"<!-- yl:cards (.*?) -->.*?<!-- /yl:cards -->", cards_block, text, flags=re.S)

    def count_block(m: re.Match) -> str:
        return f"<!-- yl:count {m.group(1)} -->{live_count(cat, m.group(1))}<!-- /yl:count -->"

    text = re.sub(r"<!-- yl:count (\S+) -->.*?<!-- /yl:count -->", count_block, text, flags=re.S)
    text = swap(r"<!-- yl:folders -->.*?<!-- /yl:folders -->", "<!-- yl:folders -->\n" + folders(cat) + "\n<!-- /yl:folders -->", text)
    item = next((i for i in cat["items"] if i["href"] == path), None)
    if item and item.get("next"):
        text = swap(r"<!-- yl:next -->.*?<!-- /yl:next -->", "<!-- yl:next -->\n" + next_block(cat, item) + "\n<!-- /yl:next -->", text)
    if "<!-- yl:related -->" in text:
        rel = related_block(cat, path)
        if not rel:
            raise SystemExit(f"related: {path} has a marker but no related refs")
        text = swap(r"<!-- yl:related -->.*?<!-- /yl:related -->", "<!-- yl:related -->\n" + rel + "\n<!-- /yl:related -->", text)
    text = re.sub(
        r'(<script type="application/ld\+json" data-yl="itemlist:(\w+)">).*?(</script>)',
        lambda m: m.group(1) + "\n" + item_list(cat, m.group(2)) + "\n" + m.group(3), text, flags=re.S)
    return text


def pages(root: Path) -> list[Path]:
    out = []
    for p in sorted(root.rglob("*.html")):
        rel = p.relative_to(root).as_posix()
        if rel.startswith(("partials/", ".git/")):
            continue
        body = p.read_text(encoding="utf-8")
        if 'class="site-header"' in body:
            out.append(p)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Sync shared page parts.")
    ap.add_argument("--check", action="store_true", help="report stale pages, write nothing")
    ap.add_argument("--root", type=Path, default=ROOT)
    args = ap.parse_args(argv)
    cat = load(args.root)
    stale = []
    todo = pages(args.root)
    for p in todo:
        old = p.read_text(encoding="utf-8")
        new = render(cat, p.relative_to(args.root).as_posix(), old)
        if new != old:
            stale.append(p.relative_to(args.root).as_posix())
            if not args.check:
                p.write_text(new, encoding="utf-8")
    verb = "stale" if args.check else "updated"
    print(f"sync_site: {len(todo)} pages, {len(stale)} {verb}")
    for rel in stale:
        print("  " + rel)
    return 1 if args.check and stale else 0


if __name__ == "__main__":
    sys.exit(main())
