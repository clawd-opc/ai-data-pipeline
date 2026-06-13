"""RSS feed reader — returns a list of dicts with title, link, summary, published."""

import datetime

from .file_source import csv_fetch, json_fetch, text_fetch  # noqa: F401

try:
    import feedparser
    HAS_FEEDPARSER = True
except ImportError:
    HAS_FEEDPARSER = False


def rss_fetch(url):
    """Fetch and parse an RSS feed. Returns list of dicts.

    Each item: {title, link, summary, published, source_url}
    """
    if not HAS_FEEDPARSER:
        raise ImportError(
            "feedparser is required for RSS sources. Install with: pip install feedparser"
        )

    feed = feedparser.parse(url)

    if feed.bozo and not feed.entries:
        raise ValueError(f"Failed to parse RSS feed at {url}: {feed.bozo_exception}")

    items = []
    for entry in feed.entries:
        items.append({
            "title": entry.get("title", "").strip(),
            "link": entry.get("link", "").strip(),
            "summary": _clean_html(entry.get("summary", entry.get("description", ""))),
            "published": _parse_date(entry),
            "source_url": url,
            "source_type": "rss",
        })
    return items


def _clean_html(text):
    """Strip HTML tags from text."""
    import re
    if not text:
        return ""
    clean = re.sub(r"<[^>]+>", "", text)
    return clean.strip()


def _parse_date(entry):
    """Extract a date string from an RSS entry."""
    for field in ("published_parsed", "updated_parsed"):
        t = entry.get(field)
        if t:
            try:
                return datetime.datetime(*t[:6]).isoformat()
            except (TypeError, ValueError):
                pass
    return ""
