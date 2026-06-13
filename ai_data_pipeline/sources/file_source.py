"""File-based sources — read CSV and JSON data files."""

import csv
import io
import json
import os


def csv_fetch(path):
    """Read a CSV file and return a list of dicts (one per row).

    The first row is treated as headers. Extra columns become 'col_0', 'col_1', etc.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        items = []
        for row in reader:
            # Pick the real text field — don't JSON-dump the whole row
            text = row.get("text", row.get("content", row.get("description", "")))
            if not text:
                # Fallback: use first long-enough column
                for val in row.values():
                    if val and len(str(val)) > 20:
                        text = str(val)
                        break
            if not text:
                text = json.dumps(row, ensure_ascii=False)

            items.append({
                "title": _pick_title(row),
                "text": text,
                "source_file": path,
                "source_type": "csv",
                "raw": row,
            })
        return items


def json_fetch(path):
    """Read a JSON file and return a list of dicts.

    The file should be a JSON array of objects, or a dict with an "items" key.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, dict):
        # Try common array keys
        for key in ("items", "data", "entries", "results"):
            if key in data and isinstance(data[key], list):
                data = data[key]
                break

    if not isinstance(data, list):
        raise ValueError(f"JSON file must contain an array, got {type(data).__name__}")

    items = []
    for i, entry in enumerate(data):
        if isinstance(entry, str):
            entry = {"title": f"Item {i+1}", "text": entry}
        elif isinstance(entry, dict):
            pass
        else:
            entry = {"title": f"Item {i+1}", "text": str(entry)}

        items.append({
            "title": entry.get("title", f"Item {i+1}"),
            "text": entry.get("text", entry.get("content", str(entry))),
            "source_file": path,
            "source_type": "json",
            "raw": entry,
        })

    return items


def text_fetch(*texts):
    """Accept one or more plain text strings. Returns list of dicts."""
    items = []
    for i, text in enumerate(texts):
        if not isinstance(text, str):
            text = str(text)
        # Use first line or first ~60 chars as title
        title = text.split("\n")[0].strip()[:80] or f"Item {i+1}"
        items.append({
            "title": title,
            "text": text.strip(),
            "source_type": "text",
        })
    return items


def _pick_title(row):
    """Pick the best title field from a CSV row."""
    for key in ("title", "Title", "name", "Name", "headline", "Headline"):
        if key in row and row[key]:
            return str(row[key]).strip()
    # Fallback: first non-empty column
    for val in row.values():
        if val:
            return str(val).strip()[:100]
    return "Untitled"
