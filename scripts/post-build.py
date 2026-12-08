#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Finish the site that `ssg build` wrote, using the values in ssg.toml.

Idempotent: running it twice gives the same tree.

- Points og:url and the hreflang alternate at each page's own canonical
  URL, replaces any development host with base_url, and marks the 404
  and thank-you pages noindex.
- Writes one sitemap.xml and llms.txt for the indexable pages, dated by
  the last commit, so a rebuild of the same commit gives the same files.
- Publishes robots.txt, the RFC 9116 security.txt at both paths, and
  the 404 page as the root 404.html only (the Worker serves it with a
  404 status for any missing path).
- Removes what the site must not publish: the per-directory copies of
  sitemap/rss/robots/manifest, the news sitemap, the empty CNAME and
  humans.txt, ssg's caches and sidecars, and the agent API (it describes
  L90S as a Person and nothing links to it).
- Fails unless every same-site #fragment resolves, every SRI hash
  matches its file and ssg's quality gate passed every pillar.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

CONFIG = tomllib.loads(Path("ssg.toml").read_text(encoding="utf-8"))
BASE = CONFIG["base_url"].rstrip("/")
OUT = Path(CONFIG["output_dir"])
NOINDEX = {"404", "thanks"}
NESTED_COPIES = (
    "sitemap.xml",
    "rss.xml",
    "news-sitemap.xml",
    "robots.txt",
    "manifest.json",
)
DROPPED_FILES = ("news-sitemap.xml", "CNAME", ".ssg-plugin-cache.json")
DROPPED_DIRS = (".meta", ".ssg-cache", ".ssg", "api")
DESCRIPTION = re.compile(r'<meta name="description" content="([^"]*)"')
DEV_HOSTS = ("http://127.0.0.1:8000", "http://localhost:8000", "http://localhost:3000")
CANONICAL = re.compile(r'<link rel="canonical" href="([^"]+)"\s*/?>')
ROBOTS_META = re.compile(r'<meta name="robots" content="[^"]*"\s*/?>')
THEME_COLOUR = "#173c67"
ICONS = [
    {
        "src": "https://cloudcdn.pro/l90s/v1/icons/192x192.png",
        "sizes": "192x192",
        "type": "image/png",
    },
    {
        "src": "https://cloudcdn.pro/l90s/v1/icons/512x512.png",
        "sizes": "512x512",
        "type": "image/png",
    },
]


def last_commit_date() -> str:
    date = os.environ.get("SITE_DATE")
    if date:
        return date
    out = subprocess.run(
        ["git", "log", "-1", "--format=%cs"],
        capture_output=True,
        text=True,
        check=False,
    )
    return out.stdout.strip() or "1970-01-01"


def section(page: Path) -> str:
    rel = page.relative_to(OUT).parts
    return rel[0] if len(rel) > 1 else ""


def fix_page(page: Path, noindex: bool) -> str | None:
    text = page.read_text(encoding="utf-8")
    for dev in DEV_HOSTS:
        text = text.replace(dev, BASE)
    m = CANONICAL.search(text)
    url = m.group(1) if m else None
    if url:
        text = re.sub(
            r'(<meta property="og:url" content=")[^"]*(")', rf"\g<1>{url}\g<2>", text
        )
        text = re.sub(
            r'(<link rel="alternate" href=")[^"]*(" hreflang=)',
            rf"\g<1>{url}\g<2>",
            text,
        )
    desc = DESCRIPTION.search(text)
    if desc:
        # ssg derives the social descriptions from the page text; use the
        # page's own description, as the meta description does.
        text = re.sub(
            r'(<meta (?:property="og|name="twitter):description" content=")[^"]*(")',
            lambda m: m.group(1) + desc.group(1) + m.group(2),
            text,
        )
    if noindex:
        text, count = ROBOTS_META.subn(
            '<meta name="robots" content="noindex, follow">', text
        )
        if count != 1:
            sys.exit(f"post-build: expected one robots meta in {page}, found {count}")
    page.write_text(text, encoding="utf-8")
    return url


def title_of(page: Path) -> str:
    m = re.search(
        r"<title>(.*?)</title>", page.read_text(encoding="utf-8"), flags=re.DOTALL
    )
    return m.group(1).strip() if m else page.parent.name


def fix_pages() -> list[tuple[str, str]]:
    """Fix every page; return (canonical URL, title) of the indexable ones."""
    entries = []
    for page in sorted(OUT.rglob("*.html")):
        if page.name == "404.html":
            continue
        noindex = section(page) in NOINDEX
        url = fix_page(page, noindex)
        if url and not noindex:
            entries.append((url, title_of(page)))
    return entries


def write_sitemap(entries: list[tuple[str, str]], date: str) -> None:
    urls = "".join(
        f"  <url>\n    <loc>{u}</loc>\n    <lastmod>{date}</lastmod>\n  </url>\n"
        for u, _ in entries
    )
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n',
        encoding="utf-8",
    )


def write_llms(entries: list[tuple[str, str]]) -> None:
    pages = "".join(f"- [{t}]({u})\n" for u, t in entries)
    (OUT / "llms.txt").write_text(
        f"# {CONFIG['site_name']}\n\n> {CONFIG['site_description']}\n\n## Pages\n\n{pages}",
        encoding="utf-8",
    )


def fix_manifest() -> None:
    path = OUT / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["theme_color"] = THEME_COLOUR
    manifest["background_color"] = "#fbf9f0"
    manifest["start_url"] = "/"
    manifest["icons"] = ICONS
    path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def publish_files() -> None:
    shutil.copy2("robots.txt", OUT / "robots.txt")
    shutil.copytree(".well-known", OUT / ".well-known", dirs_exist_ok=True)
    shutil.copy2(".well-known/security.txt", OUT / "security.txt")
    built_404 = OUT / "404" / "index.html"
    if built_404.is_file():
        shutil.copy2(built_404, OUT / "404.html")
        shutil.rmtree(OUT / "404")


def prune() -> int:
    removed = 0
    for page in OUT.rglob("index.html"):
        if page.parent == OUT:
            continue
        for name in NESTED_COPIES:
            copy = page.parent / name
            if copy.is_file():
                copy.unlink()
                removed += 1
    for name in DROPPED_FILES:
        (OUT / name).unlink(missing_ok=True)
    for name in DROPPED_DIRS:
        shutil.rmtree(OUT / name, ignore_errors=True)
    humans = OUT / "humans.txt"
    if humans.is_file() and not humans.read_text(encoding="utf-8").strip():
        humans.unlink()
    return removed


def _unlisted(url: str) -> bool:
    return any(url.rstrip("/").endswith("/" + name) for name in NOINDEX)


def prune_feeds() -> None:
    """Drop the 404 and thank-you pages from the RSS, Atom and JSON feeds."""
    for name, tag, link in (
        ("rss.xml", "item", r"<link>([^<]+)</link>"),
        ("atom.xml", "entry", r'<link href="([^"]+)"'),
    ):
        path = OUT / name
        if not path.is_file():
            continue

        def keep(match: re.Match[str], link: str = link) -> str:
            found = re.search(link, match.group(0))
            return "" if found and _unlisted(found.group(1)) else match.group(0)

        text = re.sub(
            rf"\s*<{tag}>.*?</{tag}>",
            keep,
            path.read_text(encoding="utf-8"),
            flags=re.DOTALL,
        )
        path.write_text(text, encoding="utf-8")
    feed_path = OUT / "feed.json"
    if feed_path.is_file():
        feed = json.loads(feed_path.read_text(encoding="utf-8"))
        feed["items"] = [
            i for i in feed.get("items", []) if not _unlisted(i.get("url", ""))
        ]
        feed_path.write_text(
            json.dumps(feed, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )


def check_sri() -> list[str]:
    """Each local <script>/<link> with integrity= must match its file."""
    bad = []
    tag = re.compile(r'<(?:script|link)\b[^>]*\bintegrity="([^"]+)"[^>]*>')
    for page in sorted(OUT.rglob("*.html")):
        for m in tag.finditer(page.read_text(encoding="utf-8")):
            ref = re.search(r'\b(?:src|href)="(/[^"]+)"', m.group(0))
            if not ref:
                continue
            algo, _, want = m.group(1).partition("-")
            asset = OUT / ref.group(1).lstrip("/")
            got = (
                base64.b64encode(
                    hashlib.new(algo, asset.read_bytes()).digest()
                ).decode()
                if asset.is_file()
                else "missing"
            )
            if got != want:
                bad.append(
                    f"{page.relative_to(OUT)}: {ref.group(1)} ({got if got == 'missing' else 'hash differs'})"
                )
    return bad


def check_fragments() -> list[str]:
    """Every link to /page/#id on this site must land on an existing id."""
    ids = {}
    for page in OUT.rglob("index.html"):
        url = "/" + str(page.parent.relative_to(OUT)).replace(".", "") + "/"
        ids[url.replace("//", "/")] = set(
            re.findall(r'\bid="([^"]+)"', page.read_text(encoding="utf-8"))
        )
    bad = []
    for page in sorted(OUT.rglob("*.html")):
        for path, frag in re.findall(
            r'href="(/[^"#?]*)#([^"]+)"', page.read_text(encoding="utf-8")
        ):
            target = path if path.endswith("/") else path + "/"
            if frag not in ids.get(target, set()):
                bad.append(f"{page.relative_to(OUT)}: {path}#{frag}")
    return sorted(set(bad))


def quality_gate_issues() -> list[str]:
    report = json.loads((OUT / "quality-gate-report.json").read_text(encoding="utf-8"))
    issues = [
        f"{name}: {issue}"
        for name, p in report["pillars"].items()
        for issue in p["issues"]
    ]
    if report["passed_pillars"] != report["total_pillars"]:
        issues.append(
            f"{report['passed_pillars']}/{report['total_pillars']} pillars passed"
        )
    return issues


def fail_on(label: str, problems: list[str]) -> None:
    if problems:
        print(f"{label}:\n  " + "\n  ".join(problems), file=sys.stderr)
        sys.exit(1)


def main() -> None:
    date = last_commit_date()
    entries = fix_pages()
    write_sitemap(entries, date)
    write_llms(entries)
    fix_manifest()
    publish_files()
    removed = prune()
    prune_feeds()
    print(
        f"post-build: {len(entries)} pages in sitemap.xml, dated {date}; removed {removed} nested copies"
    )
    fail_on("broken #fragment links", check_fragments())
    fail_on("SRI check failed", check_sri())
    fail_on("quality gate failed", quality_gate_issues())
    print("quality gate: every pillar passed, 0 issues")


if __name__ == "__main__":
    main()
