"""AI processors — classify, extract, deduplicate, and filter data items.

Each processor is a function that takes (items, **kwargs) and returns items.
Processors can be chained: items → classify → extract → dedup → filter → sink.
"""

import json
import os
import re
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from ..embeddings import embed, cosine_similarity


# =========================== classify ===========================

CLASSIFY_PROMPT = """Classify the following text into exactly ONE of these categories: {categories}

Return ONLY the category name, nothing else. If unsure, pick the best match.

Text: {text}

Category:"""


def classify(items, categories=None, api_key=None, base_url=None, model=None):
    """Classify each item into one of the given categories. Requires LLM API.

    Adds 'category' and 'category_confidence' fields to each item.
    Items that fail classification get category='unknown'.
    """
    if not items:
        return items

    categories = categories or ["tech", "finance", "health", "science", "other"]

    key = api_key or os.environ.get("OPENAI_API_KEY")
    base = base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
    model = model or os.environ.get("CLASSIFY_MODEL", "gpt-4.1-mini")

    if not key:
        # No API key — assign 'unknown' to all items (graceful degradation)
        for item in items:
            item["category"] = "unknown"
            item["category_confidence"] = 0.0
        return items

    cat_list = ", ".join(categories)

    for item in items:
        text = item.get("text", item.get("title", ""))
        if not text or len(text) < 10:
            item["category"] = "unknown"
            item["category_confidence"] = 0.0
            continue

        prompt = CLASSIFY_PROMPT.format(categories=cat_list, text=text[:2000])

        try:
            result = _call_llm(prompt, key, base, model, max_tokens=20)
            category = result.strip().lower()
            # Match against known categories
            matched = "unknown"
            for c in categories:
                if c.lower() in category:
                    matched = c
                    break
            item["category"] = matched
            item["category_confidence"] = 1.0 if matched != "unknown" else 0.3
        except Exception:
            item["category"] = "unknown"
            item["category_confidence"] = 0.0

    return items


# =========================== extract ===========================

EXTRACT_PROMPT = """Extract key information from the following text. Return a JSON object with these fields:

- title: a concise title (max 80 chars)
- summary: one-sentence summary (max 100 chars)
- keywords: 3-5 relevant keywords (as a JSON array)
- sentiment: "positive", "negative", or "neutral"

Return ONLY the JSON object, no explanation.

Text: {text}

JSON:"""


def extract(items, api_key=None, base_url=None, model=None):
    """Extract title, summary, keywords, and sentiment from each item's text.

    Adds fields: 'extracted_title', 'summary', 'keywords', 'sentiment'.
    Falls back to rule-based extraction when no API key available.
    """
    if not items:
        return items

    key = api_key or os.environ.get("OPENAI_API_KEY")
    base = base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
    model = model or os.environ.get("EXTRACT_MODEL", "gpt-4.1-mini")

    for item in items:
        text = item.get("text", item.get("title", ""))
        if not text or len(text) < 20:
            _rule_extract(item, text)
            continue

        if key:
            prompt = EXTRACT_PROMPT.format(text=text[:2000])
            try:
                result = _call_llm(prompt, key, base, model, max_tokens=200)
                data = _parse_json_safe(result)
                item["extracted_title"] = data.get("title", item.get("title", ""))
                item["summary"] = data.get("summary", "")
                item["keywords"] = data.get("keywords", [])
                item["sentiment"] = data.get("sentiment", "neutral")
                continue
            except Exception:
                pass

        # Fallback: rule-based extraction
        _rule_extract(item, text)

    return items


def _rule_extract(item, text):
    """Simple rule-based extraction when LLM is unavailable."""
    item["extracted_title"] = item.get("title", text[:80] if text else "")
    # First sentence as summary
    sentences = re.split(r"[。.!！?\n]", text)
    summary = sentences[0].strip()[:100] if sentences else ""
    item["summary"] = summary
    # Simple keyword extraction: pick longest words
    words = re.findall(r"[\w\u4e00-\u9fff]+", text)
    word_freq = {}
    for w in words:
        if len(w) >= 2:
            word_freq[w] = word_freq.get(w, 0) + 1
    sorted_words = sorted(word_freq.items(), key=lambda x: (len(x[0]), x[1]), reverse=True)
    item["keywords"] = [w for w, _ in sorted_words[:5]]
    item["sentiment"] = "neutral"


# =========================== deduplicate ===========================

def deduplicate(items, threshold=0.85, backend="local", **kwargs):
    """Remove near-duplicate items using semantic similarity.

    Two items with cosine_similarity > threshold are considered duplicates.
    Only the first occurrence is kept.

    Falls back gracefully if embedding is unavailable (keeps all items).
    """
    if len(items) <= 1:
        return items

    # Get text for each item to compare
    texts = []
    for item in items:
        t = item.get("extracted_title", item.get("title", ""))
        if not t:
            t = item.get("text", "")[:200]
        texts.append(t)

    # Try embedding; fall back to keeping all items if unavailable
    try:
        vecs = embed(texts, backend=backend, **kwargs)
    except (ImportError, RuntimeError, ModuleNotFoundError):
        print("[dedup] Embedding backend unavailable — skipping semantic dedup, keeping all items")
        return items

    # Find duplicates
    keep = [True] * len(items)
    for i in range(len(items)):
        if not keep[i]:
            continue
        for j in range(i + 1, len(items)):
            if not keep[j]:
                continue
            try:
                sim = cosine_similarity(vecs[i], vecs[j])
                if sim > threshold:
                    keep[j] = False
            except Exception:
                pass

    return [item for item, k in zip(items, keep) if k]


# =========================== filter ===========================

def filter_items(items, category=None, keywords=None, sentiment=None):
    """Filter items by category, keywords, or sentiment.

    Args:
        category: keep only items with this category
        keywords: keep items containing any of these keywords (in title or text)
        sentiment: keep only positive/negative/neutral
    """
    if not items:
        return items

    result = []
    for item in items:
        if category and item.get("category", "") != category:
            continue
        if sentiment and item.get("sentiment", "") != sentiment:
            continue
        if keywords:
            haystack = (item.get("title", "") + " " + item.get("text", "")).lower()
            if not any(kw.lower() in haystack for kw in keywords):
                continue
        result.append(item)
    return result


# =========================== helpers ===========================

def _call_llm(prompt, api_key, base_url, model, max_tokens=200):
    """Call an OpenAI-compatible chat completion API."""
    data = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.1,
    }).encode()

    req = Request(
        f"{base_url}/chat/completions",
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )

    try:
        with urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read())
        return body["choices"][0]["message"]["content"].strip()
    except HTTPError as e:
        raise RuntimeError(f"LLM API call failed: {e.read().decode()[:200]}")
    except URLError as e:
        raise RuntimeError(f"LLM API unreachable: {e}")


def _parse_json_safe(text):
    """Parse JSON from LLM output, handling code blocks and extra text."""
    text = text.strip()
    # Extract from ```json ... ``` block
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if m:
        text = m.group(1).strip()
    # Find first { ... }
    m = re.search(r"\{[\s\S]*\}", text)
    if m:
        text = m.group(0)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}
