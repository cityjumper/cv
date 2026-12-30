"""Freeze the public SimuCraft site (from a locally running simucraft-marketplace) into docs/simucraft/.

The marketplace site is server-rendered (FastAPI + Jinja2). This crawls the showcase pages - home, IDE, Examples,
Languages, Docs (with every guide) and About, in all five languages - and writes them as plain static files:

* every root-absolute link becomes relative, so the copy works under /cv/simucraft/ (and opened from disk);
* links to what needs the live marketplace (search, sign-in, component listings, API, download) are removed:
  a section left with only such links goes, a button or nav link goes, any other link keeps its text;
* the header gets a link back to the CV.

Run the marketplace first, with the address the copy will be published at (it is used for canonical links):

    cd simucraft-marketplace
    PUBLIC_BASE_URL=https://cityjumper.github.io/cv/simucraft uv run uvicorn app.main:app --port 8765

then, from this repository:

    uv run --no-project --with beautifulsoup4 python scripts/freeze_simucraft.py [--base http://localhost:8765]
"""

from __future__ import annotations

import argparse
import posixpath
import re
import shutil
import sys
import urllib.error
import urllib.request
from collections import deque
from pathlib import Path
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

OUT = Path(__file__).resolve().parent.parent / "docs" / "simucraft"
CV_LINK = "https://cityjumper.github.io/cv/hobbies/#simucraft"
LANG = r"(?:/(?:zh|hi|es|fr))"
PAGE = re.compile(
    rf"^{LANG}?(?:/|/ide|/languages|/docs|/about|/docs/guides/[a-z0-9-]+(?:/[a-z0-9-]+)?)?$"
    rf"|^{LANG}?/examples$|^/examples/[a-z0-9_]+(?:{LANG})?$"
)
FILE = re.compile(r"^/examples/[a-z0-9_]+/model\.json$|^/static/[A-Za-z0-9_./-]+$")
SEEDS = [p for lang in ("", "/zh", "/hi", "/es", "/fr") for p in (lang or "/", f"{lang}/ide", f"{lang}/languages", f"{lang}/docs", f"{lang}/about", f"{lang}/examples")]
URL_ATTRS = ("href", "src", "poster", "action")


def out_path(path: str) -> str:
    """Site path -> file path inside OUT (pages become <dir>/index.html)."""
    if FILE.match(path):
        return path.lstrip("/")
    return posixpath.join(path.strip("/"), "index.html") if path.strip("/") else "index.html"


def page_dir(path: str) -> str:
    return posixpath.dirname(out_path(path)) or "."


def classify(url: str) -> tuple[str, str, str] | None:
    """(kind, path, fragment) for a root-absolute link of the site, kind = page | file | dead; None = leave alone."""
    if not url.startswith("/") or url.startswith("//"):
        return None
    parts = urlsplit(url)
    path = parts.path or "/"
    if FILE.match(path):
        return "file", path, parts.fragment
    if PAGE.match(path):
        return "page", path, parts.fragment
    return "dead", path, parts.fragment


def relative(from_page: str, kind: str, path: str, fragment: str) -> str:
    here = page_dir(from_page)
    if kind == "file":
        rel = posixpath.relpath(out_path(path), here)
    else:
        target = posixpath.dirname(out_path(path)) or "."
        rel = posixpath.relpath(target, here)
        rel = "./" if rel == "." else rel + "/"
    return rel + (f"#{fragment}" if fragment else "")


def drop_dead_links(soup: BeautifulSoup, page: str) -> None:
    for form in soup.find_all("form"):
        c = classify(form.get("action", ""))
        if c and c[0] == "dead":
            form.decompose()
    # a section whose every link is dead (search, category tiles) goes as a whole
    for section in soup.find_all("section"):
        links = [classify(a.get("href", "")) for a in section.find_all("a")]
        links = [c for c in links if c]
        if links and all(c[0] == "dead" for c in links):
            section.decompose()
    for a in soup.find_all("a"):
        c = classify(a.get("href", ""))
        if not c or c[0] != "dead":
            continue
        classes = a.get("class") or []
        if "button" in classes or a.find_parent("nav") or a.find_parent("header"):
            parent = a.parent
            a.decompose()
            if parent is not None and parent.name in ("p", "li") and not parent.get_text(strip=True) and not parent.find("img"):
                parent.decompose()
        elif a.parent is not None and a.parent.name == "li" and a.find_parent("ul", class_="claims"):
            a.parent.decompose()  # "See a validated component": the whole claim goes, not just its link
        elif a.parent is not None and a.parent.name == "p" and a.parent.get_text(strip=True) == a.get_text(strip=True):
            a.parent.decompose()  # a paragraph that is only the link (the component counts on Languages)
        else:
            a.unwrap()


def add_cv_link(soup: BeautifulSoup) -> None:
    nav = soup.select_one("header.topbar nav")
    if nav is not None:
        a = soup.new_tag("a", href=CV_LINK)
        a.string = "CV"
        nav.append(a)


def rewrite(soup: BeautifulSoup, page: str, found: set[str]) -> None:
    for tag in soup.find_all(True):
        for attr in URL_ATTRS:
            v = tag.get(attr)
            if not isinstance(v, str):
                continue
            c = classify(v)
            if c and c[0] != "dead":
                found.add(c[1])
                tag[attr] = relative(page, *c)
        srcset = tag.get("srcset")
        if isinstance(srcset, str):
            items = []
            for item in srcset.split(","):
                bits = item.strip().split()
                c = classify(bits[0]) if bits else None
                if c and c[0] != "dead":
                    found.add(c[1])
                    bits[0] = relative(page, *c)
                items.append(" ".join(bits))
            tag["srcset"] = ", ".join(items)


def fetch(base: str, path: str) -> tuple[bytes, str]:
    with urllib.request.urlopen(base + path, timeout=60) as r:
        return r.read(), r.headers.get_content_type()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="http://localhost:8765")
    args = ap.parse_args()
    if OUT.exists():
        shutil.rmtree(OUT)
    queue, seen, failed = deque(SEEDS), set(SEEDS), []
    pages = files = 0
    while queue:
        path = queue.popleft()
        try:
            body, ctype = fetch(args.base, path)
        except urllib.error.HTTPError as e:
            failed.append(f"{e.code} {path}")
            continue
        dest = OUT / out_path(path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if ctype == "text/html":
            soup = BeautifulSoup(body.decode("utf-8"), "html.parser")
            drop_dead_links(soup, path)
            add_cv_link(soup)
            found: set[str] = set()
            rewrite(soup, path, found)
            dest.write_text(str(soup), encoding="utf-8")
            pages += 1
            for p in sorted(found - seen):
                seen.add(p)
                queue.append(p)
        else:
            dest.write_bytes(body)
            files += 1
    print(f"{pages} pages, {files} files -> {OUT}")
    for f in failed:
        print("not frozen:", f, file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
