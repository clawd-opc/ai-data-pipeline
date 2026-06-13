"""Pipeline orchestration — chain Source → Processors → Sink."""

import datetime
import json


class Pipeline:
    """A data pipeline that runs items through stages: source → process → sink.

    Usage:
        from ai_data_pipeline import Pipeline
        from ai_data_pipeline.sources import RSSSource
        from ai_data_pipeline.processors import classify, deduplicate
        from ai_data_pipeline.sinks import JSONSink

        pipe = Pipeline()
        pipe.add_source(RSSSource("https://example.com/feed.xml"))
        pipe.add_processor(classify, categories=["tech", "finance", "other"])
        pipe.add_processor(deduplicate, threshold=0.85)
        pipe.add_sink(JSONSink("output.json"))
        result = pipe.run()
    """

    def __init__(self, name=None):
        self.name = name or f"pipeline-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}"
        self.sources = []
        self.processors = []
        self.sinks = []
        self.stats = {"items_collected": 0, "items_after_processing": 0}

    def add_source(self, source_fn, *args, **kwargs):
        """Add a data source. source_fn is a callable returning iterable of dicts."""
        self.sources.append((source_fn, args, kwargs))
        return self

    def add_processor(self, processor_fn, *args, **kwargs):
        """Add a processing step. processor_fn(items) -> items."""
        self.processors.append((processor_fn, args, kwargs))
        return self

    def add_sink(self, sink_fn, *args, **kwargs):
        """Add an output sink. sink_fn(items) writes somewhere."""
        self.sinks.append((sink_fn, args, kwargs))
        return self

    def run(self):
        """Collect from all sources, pipe through processors, write to sinks.

        Returns a dict with stats and a sample of output.
        """
        # === 1. Collect ===
        items = []
        for fn, args, kwargs in self.sources:
            result = fn(*args, **kwargs)
            if isinstance(result, list):
                items.extend(result)
            else:
                items.extend(list(result))

        self.stats["items_collected"] = len(items)

        # === 2. Process ===
        for proc_fn, args, kwargs in self.processors:
            result = proc_fn(items, *args, **kwargs)
            if not isinstance(result, list):
                raise TypeError(
                    f"Processor {proc_fn.__name__} must return a list, "
                    f"got {type(result).__name__}"
                )
            items = result

        self.stats["items_after_processing"] = len(items)

        # === 3. Sink ===
        for sink_fn, args, kwargs in self.sinks:
            sink_fn(items, *args, **kwargs)

        return {
            "pipeline": self.name,
            **self.stats,
            "sample": items[:3] if items else [],
        }

    def summary(self):
        """Return a human-readable summary of what happened."""
        lines = []
        lines.append("=" * 64)
        lines.append(f"  Pipeline: {self.name}")
        lines.append("=" * 64)
        lines.append(f"  Items collected : {self.stats['items_collected']}")
        lines.append(f"  After processing: {self.stats['items_after_processing']}")
        lines.append("-" * 64)
        if self.stats["items_after_processing"] == 0:
            lines.append("  (no items after processing)")
        else:
            retained = self.stats["items_after_processing"]
            original = self.stats["items_collected"]
            if original != retained:
                lines.append(f"  Removed {original - retained} items (filtered/deduped)")
        lines.append("=" * 64)
        return "\n".join(lines)
