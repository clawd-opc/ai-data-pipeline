#!/usr/bin/env python3
"""Demo: CSV → classify + extract + dedup → JSON + Markdown report.

This demo runs WITHOUT an LLM API key — it uses rule-based extraction
and skips LLM classification. For full AI features, set OPENAI_API_KEY.

Usage:
    python3 examples/demo.py
    OPENAI_API_KEY=sk-xxx python3 examples/demo.py  # full AI mode
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai_data_pipeline import Pipeline
from ai_data_pipeline.sources.file_source import csv_fetch
from ai_data_pipeline.processors import classify, extract, deduplicate, filter_items
from ai_data_pipeline.sinks import json_sink, markdown_sink, csv_sink


def main():
    data_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(data_dir, "sample_data.csv")
    out_dir = os.path.join(data_dir, "output")
    os.makedirs(out_dir, exist_ok=True)

    has_api_key = bool(os.environ.get("OPENAI_API_KEY"))
    mode = "AI 增强" if has_api_key else "规则模式 (无 API key)"

    print("=" * 64)
    print("  AI-DATA-PIPELINE DEMO")
    print(f"  Mode: {mode}")
    print("=" * 64)
    print()

    # Build pipeline
    pipe = Pipeline(name="demo-csv-pipeline")

    # Source: CSV file
    pipe.add_source(csv_fetch, csv_path)

    # Processors
    pipe.add_processor(classify, categories=["tech", "finance", "other"])
    pipe.add_processor(extract)
    pipe.add_processor(deduplicate, threshold=0.85)

    # Sinks
    pipe.add_sink(json_sink, os.path.join(out_dir, "output.json"))
    pipe.add_sink(markdown_sink, os.path.join(out_dir, "report.md"))
    pipe.add_sink(csv_sink, os.path.join(out_dir, "output.csv"))

    # Run
    print("Running pipeline...")
    print(f"  Source : {csv_path}")
    print(f"  Steps  : classify → extract → deduplicate")
    print(f"  Output : {out_dir}/")
    print()

    result = pipe.run()

    print(pipe.summary())
    print()

    # Show sample
    print("Sample output (first 3 items):")
    print("-" * 64)
    for i, item in enumerate(result["sample"], 1):
        title = item.get("extracted_title", item.get("title", "?"))
        cat = item.get("category", "?")
        summary = item.get("summary", "")[:80]
        kws = ", ".join(item.get("keywords", []))
        print(f"  {i}. [{cat}] {title}")
        print(f"     {summary}")
        if kws:
            print(f"     Keywords: {kws}")
        print()
    print("-" * 64)
    print()
    print(f"Full output: {out_dir}/")
    print(f"  JSON  : output.json")
    print(f"  Report: report.md")
    print(f"  CSV   : output.csv")


if __name__ == "__main__":
    main()
