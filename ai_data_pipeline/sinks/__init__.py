"""Output sinks — write processed items to JSON, Markdown, or CSV."""

import csv
import json
import os
from datetime import datetime


def json_sink(items, output_path=None):
    """Write items to a JSON file. Returns the JSON string if no path given."""
    output = json.dumps(items, ensure_ascii=False, indent=2)
    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(output)
    return output


def markdown_sink(items, output_path=None):
    """Generate a Markdown report, grouped by category. Writes to file if path given."""

    # Group by category
    by_category = {}
    for item in items:
        cat = item.get("category", "unknown")
        by_category.setdefault(cat, []).append(item)

    lines = []
    lines.append("# Data Pipeline Report")
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"Total items: {len(items)}")
    lines.append("")

    # Stats table
    lines.append("## Summary by Category")
    lines.append("")
    lines.append("| Category | Count |")
    lines.append("|----------|-------|")
    for cat, cat_items in sorted(by_category.items()):
        lines.append(f"| {cat} | {len(cat_items)} |")
    lines.append("")

    # Items per category
    for cat, cat_items in sorted(by_category.items()):
        lines.append(f"## {cat.title()} ({len(cat_items)} items)")
        lines.append("")
        for i, item in enumerate(cat_items, 1):
            title = item.get("extracted_title", item.get("title", "Untitled"))
            summary = item.get("summary", "")
            keywords = item.get("keywords", [])
            sentiment = item.get("sentiment", "neutral")
            link = item.get("link", "")

            lines.append(f"### {i}. {title}")
            if link:
                lines.append(f"[Source]({link})")
            if summary:
                lines.append(f"> {summary}")
            if keywords:
                kw_tags = " ".join(f"`{k}`" for k in keywords)
                lines.append(f"Keywords: {kw_tags}")
            lines.append(f"Sentiment: {_sentiment_icon(sentiment)} {sentiment}")
            lines.append("")

    output = "\n".join(lines)
    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(output)
    return output


def csv_sink(items, output_path, fields=None):
    """Write items to a CSV file.

    Args:
        items: list of dicts
        output_path: where to write the CSV
        fields: optional list of field names. Default: auto-detect common fields.
    """
    if not fields:
        fields = _detect_fields(items)

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for item in items:
            writer.writerow(item)

    return output_path


def _detect_fields(items):
    """Detect common fields across items."""
    common = ["title", "extracted_title", "category", "summary",
              "sentiment", "keywords", "link", "published"]
    seen = set()
    fields = []
    for f in common:
        for item in items:
            if f in item:
                if f not in seen:
                    fields.append(f)
                    seen.add(f)
                break
    # Add any other fields
    for item in items:
        for key in item:
            if key not in seen:
                fields.append(key)
                seen.add(key)
    return fields


def _sentiment_icon(sentiment):
    if sentiment == "positive":
        return "🟢"
    elif sentiment == "negative":
        return "🔴"
    return "⚪"
