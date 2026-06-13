"""ai-data-pipeline — data in, AI-processed structured data out.

Three-stage pipeline: Source → AI Processor → Structured Sink.
"""

from .pipeline import Pipeline

__all__ = ["Pipeline"]
__version__ = "0.1.0"
