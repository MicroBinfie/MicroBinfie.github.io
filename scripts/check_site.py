"""Check the built site the way a reader and a crawler meet it. Fails loudly; prints every problem.

    python scripts/check_site.py _site [scripts/episodes/work/episodes.json]

- No Markdown or HTML survives as visible text (a heading's hashes, **, stray emphasis
  asterisks, link or footnote syntax, backticks, escapes, comments, table pipes, tags).
- Every internal link and asset reference resolves to a file in the built site.
- Every JSON-LD block parses as JSON.
- With the episode list: every episode has exactly one page, and the Episodes page and llms.txt
  link to all of them.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

SITE_HOST = "microbinfie.github.io"
PUBLIC_PAGES = {
    "index.html", "pages/Episodes.html", "pages/guests.html", "pages/about.html",
    "pages/book.html", "pages/Press.html",
}

LEAKS = [
    ("heading marker", re.compile(r"(?:^|[\s“\"])#{1,6}(?=\s|$)", re.MULTILINE)),
    ("bold marker", re.compile(r"\*\*|__\w")),
    ("emphasis asterisk", re.compile(r"(?:^|[\s(“\"‘])\*(?=[\w“\"‘])|\w\*\w", re.MULTILINE)),
    ("backslash escape", re.compile(r"\\[*_#`\[\]{}<>|]")),
    ("HTML tag", re.compile(r"</?(?:sup|sub|div|span|em|strong|br|p|a|i|b|img|iframe)\b[^>]*>", re.IGNORECASE)),
    ("link syntax", re.compile(r"\]\(|\[[^\]]+\]\[\d*\]")),
    ("liquid", re.compile(r"\{\{|\{%|%\}")),
    ("code backtick", re.compile(r"`")),
    ("HTML comment", re.compile(r"<!--|-->")),
    ("attribute list", re.compile(r"\{:\s*[\w-]|\{[#.][\w-]")),
    ("table pipe row", re.compile(r"^\s*\|.*\|\s*$", re.MULTILINE)),
]


class Page(HTMLParser):
    SKIP = frozenset({"script", "style", "head", "title", "code", "pre", "svg", "noscript"})

    def __init__(self) -> None:
        super().__init__()
        self.text: list[str] = []
        self.links: list[str] = []
        self.jsonld: list[str] = []
        self.canonicals: list[str] = []
        self.metadata: dict[str, str] = {}
        self._skip = 0
        self._ld = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and a.get("rel") == "canonical" and a.get("href"):
            self.canonicals.append(a["href"])
        if tag == "meta":
            name = a.get("name") or a.get("property")
            if name and a.get("content"):
                self.metadata[name] = a["content"]
        if tag in self.SKIP:
            self._skip += 1
        if tag == "script" and a.get("type") == "application/ld+json":
            self._ld = True
            self.jsonld.append("")
        for key in ("href", "src"):
            if a.get(key) and tag in ("a", "img", "link", "script", "iframe"):
                self.links.append(a[key])
        if tag in ("p", "div", "li", "br", "tr", "h1", "h2", "h3", "h4", "blockquote"):
            self.text.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self._skip -= 1
        if tag == "script":
            self._ld = False

    def handle_data(self, data):
        if self._ld:
            self.jsonld[-1] += data
        elif not self._skip:
            self.text.append(data)


def resolves(site: Path, page: Path, ref: str) -> bool:
    url = urlparse(ref)
    if url.hostname and url.hostname != SITE_HOST:
        return True
    if url.scheme not in ("", "http", "https") or not url.path:
        return True
    path = unquote(url.path)
    target = (site / path.lstrip("/")) if path.startswith("/") else (page.parent / path)
    return target.exists() or target.with_suffix(".html").exists() or (target / "index.html").exists()


def check_search_metadata(path: str, page: Page) -> list[str]:
    problems = []
    canonical_path = "/" if path == "index.html" else f"/{path}"
    canonical = f"https://{SITE_HOST}{canonical_path}"
    if page.canonicals != [canonical] or page.metadata.get("og:url") != canonical:
        problems.append(f"{path}: canonical URL and social URL must match {canonical}")
    for name in ("description", "og:title", "og:description", "og:image", "og:image:alt"):
        if not page.metadata.get(name, "").strip():
            problems.append(f"{path}: missing {name}")
    return problems


def main(site: Path, episodes_json: Path | None) -> int:
    problems = []
    urls = {}
    episode_pages: Counter[str] = Counter()
    for page in sorted(site.rglob("*.html")):
        if "assets/book" in str(page):
            continue  # the book's own single-page HTML edition is checked by the book's build
        p = Page()
        p.feed(page.read_text(encoding="utf-8", errors="replace"))
        text = "".join(p.text)
        rel = page.relative_to(site)
        urls["/" + str(rel)] = text
        is_episode = False
        for label, pat in LEAKS:
            for m in pat.finditer(text):
                ctx = re.sub(r"\s+", " ", text[max(0, m.start() - 40): m.end() + 40]).strip()
                problems.append(f"{rel}: {label}: …{ctx}…")
        for ref in p.links:
            if not resolves(site, page, ref):
                problems.append(f"{rel}: broken link {ref}")
        for block in p.jsonld:
            try:
                entry = json.loads(block)
            except json.JSONDecodeError as e:
                problems.append(f"{rel}: JSON-LD does not parse ({e})")
                continue
            if isinstance(entry, dict) and entry.get("@type") == "PodcastEpisode":
                is_episode = True
                link = entry.get("sameAs") or entry.get("associatedMedia", {}).get("contentUrl")
                if not isinstance(link, str) or not link:
                    problems.append(f"{rel}: podcast episode has no listening URL")
                else:
                    episode_pages[link.rstrip("/")] += 1
        if is_episode or str(rel) in PUBLIC_PAGES:
            problems.extend(check_search_metadata(str(rel), p))
    if episodes_json:
        episodes = json.loads(episodes_json.read_text())
        listing = urls.get("/pages/Episodes.html", "")
        llms = (site / "llms.txt").read_text() if (site / "llms.txt").exists() else ""
        for ep in episodes:
            if not episode_pages[ep["link"].rstrip("/")]:
                problems.append(f"episode has no page: {ep['title']}")
            if ep["link"] not in llms:
                problems.append(f"llms.txt misses: {ep['title']}")
        n_list = listing.count("Listen on SoundCloud")
        if n_list != len(episodes):
            problems.append(f"Episodes page lists {n_list} episodes, the feed has {len(episodes)}")
    for link, n in episode_pages.items():
        if n > 1:
            problems.append(f"{n} pages claim episode {link}")
    known_file = Path(__file__).with_name("check_site_known.txt")
    known = [line.strip() for line in known_file.read_text().splitlines()
             if line.strip() and not line.startswith("#")] if known_file.exists() else []
    real = [pr for pr in problems if not any(k in pr for k in known)]
    for pr in problems:
        print("  known:  " if pr not in real else "  PROBLEM:", pr)
    print(f"check_site: {len(urls)} pages, {len(real)} problems, {len(problems) - len(real)} known")
    return 1 if real else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None))
