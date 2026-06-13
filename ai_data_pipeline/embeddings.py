"""Lightweight embedding interface — reuses knowledge-brain pattern.

Three backends:
  local       — sentence-transformers (free, offline, ~90MB download)
  openai      — text-embedding-ada-002 or text-embedding-3-small
  siliconflow — BAAI/bge-large-zh-v1.5 (domestic, fast)

Usage:
    from ai_data_pipeline.embeddings import embed

    vecs = embed(["hello world", "你好世界"], backend="local")
    # [[0.12, -0.34, ...], [0.45, 0.23, ...]]
"""

import os
import numpy as np


BACKENDS = ("local", "openai", "siliconflow")


def embed(texts, backend="local", **kwargs):
    """Encode a list of texts into 384-dim (local) or backend-native vectors.

    Falls back to no embedding if backend unavailable (dedup will skip gracefully).
    """
    if not texts:
        return []

    if backend == "local":
        try:
            return _embed_local(texts)
        except Exception:
            raise RuntimeError(
                "Local embedding requires 'pip install sentence-transformers'. "
                "Or use openai/siliconflow backend instead."
            )
    elif backend == "openai":
        return _embed_openai(texts, **kwargs)
    elif backend == "siliconflow":
        return _embed_siliconflow(texts, **kwargs)
    else:
        raise ValueError(f"Unknown backend: {backend}. Choose from: {BACKENDS}")


_local_model = None


def _embed_local(texts):
    global _local_model
    if _local_model is None:
        from sentence_transformers import SentenceTransformer
        model_name = os.environ.get("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
        _local_model = SentenceTransformer(model_name)
    vecs = _local_model.encode(texts, normalize_embeddings=True)
    return [v.tolist() for v in vecs]


def _embed_openai(texts, model="text-embedding-3-small", api_key=None, base_url=None):
    import json
    from urllib.request import Request, urlopen
    from urllib.error import HTTPError

    key = api_key or os.environ.get("OPENAI_API_KEY")
    base = base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")

    if not key:
        raise ValueError("OPENAI_API_KEY environment variable required for openai backend")

    data = json.dumps({"input": texts, "model": model}).encode()
    req = Request(
        f"{base}/embeddings",
        data=data,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
    )

    try:
        with urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read())
        return [item["embedding"] for item in body["data"]]
    except HTTPError as e:
        raise RuntimeError(f"OpenAI embedding failed: {e.read().decode()}")


def _embed_siliconflow(texts, api_key=None):
    return _embed_openai(
        texts,
        model="BAAI/bge-large-zh-v1.5",
        api_key=api_key or os.environ.get("SILICONFLOW_API_KEY"),
        base_url="https://api.siliconflow.cn/v1",
    )


def cosine_similarity(a, b):
    """Cosine similarity between two vectors."""
    a = np.asarray(a)
    b = np.asarray(b)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-10))
