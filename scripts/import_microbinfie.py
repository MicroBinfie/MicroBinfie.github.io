"""Add newly published SoundCloud episodes without replacing existing posts."""

from __future__ import annotations

import re
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from episodes.build_inputs import SITE, existing_posts, feed
from episodes.render import embed, feed_show_notes, number_and_title, split_front


def import_episode(episode: dict, posts: Path) -> Path:
    url = urlsplit(episode["link"])
    slug = url.path.rstrip("/").rsplit("/", 1)[-1]
    if url.scheme != "https" or url.netloc not in {"soundcloud.com", "www.soundcloud.com"}:
        raise ValueError(f"Unexpected SoundCloud URL: {episode['link']}")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", slug) or not re.fullmatch(r"\d+", episode["track"]):
        raise ValueError(f"No usable slug or track ID for {episode['link']}")

    date = parsedate_to_datetime(episode["pubdate"]).date().isoformat()
    number, title = number_and_title(episode)
    notes = feed_show_notes(episode["notes"])
    description = re.sub(r"<[^>]*>", "", episode["notes"])
    description = " ".join(description.split())
    if len(description) > 160:
        description = description[:157].rsplit(" ", 1)[0] + "…"
    metadata = {
        "layout": "page", "title": title, "date": date,
        "link": episode["link"], "episode": number, "soundcloud_track": episode["track"],
        "tags": ["microbinfie", "podcast"],
        "description": description or title,
    }
    frontmatter = yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False)
    content = f"---\n{frontmatter}---\n\n{embed(episode['track'], episode['link'], title)}\n\n## Show notes\n\n{notes}\n"
    path = posts / f"{date}-{slug}.md"
    with path.open("x", encoding="utf-8") as post:
        post.write(content)
    return path


def main() -> None:
    posts = SITE / "_posts"
    known_links = set(existing_posts())
    known_tracks = set()
    for path in posts.glob("*.md"):
        metadata, _ = split_front(path.read_text(encoding="utf-8"))
        if track := metadata.get("soundcloud_track"):
            known_tracks.add(str(track))

    for episode in feed():
        if episode["link"] in known_links or episode["track"] in known_tracks:
            continue
        post = import_episode(episode, posts)
        print(f"Added {post.name}")
        known_links.add(episode["link"])
        known_tracks.add(episode["track"])


if __name__ == "__main__":
    main()
