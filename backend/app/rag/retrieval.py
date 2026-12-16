"""Load kb.json and find the most similar chunks with numpy cosine similarity."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

DEFAULT_KB_PATH = Path(__file__).resolve().parents[2] / "kb.json"

_cache_key: tuple[str, float] | None = None
_cache_kb: dict[str, Any] | None = None


class KnowledgeBaseError(RuntimeError):
    """Raised when kb.json is missing or malformed."""


def load_kb(path: str | Path = DEFAULT_KB_PATH) -> dict[str, Any]:
    """Load kb.json, reusing the parsed copy until the file changes."""
    global _cache_key, _cache_kb
    resolved = Path(path).resolve()
    try:
        mtime = resolved.stat().st_mtime
    except OSError as exc:
        raise KnowledgeBaseError(f"Knowledge base not found: {resolved}") from exc

    key = (str(resolved), mtime)
    if _cache_key == key and _cache_kb is not None:
        return _cache_kb

    try:
        data = json.loads(resolved.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise KnowledgeBaseError("Knowledge base could not be read") from exc

    if not isinstance(data, dict) or not isinstance(data.get("chunks"), list):
        raise KnowledgeBaseError("Knowledge base has an unexpected format")
    for chunk in data["chunks"]:
        if not isinstance(chunk, dict) or "embedding" not in chunk or "text" not in chunk:
            raise KnowledgeBaseError("Knowledge base chunk is malformed")

    _cache_key, _cache_kb = key, data
    return data


def cosine_scores(query_vector: list[float], chunk_vectors: np.ndarray) -> np.ndarray:
    query = np.asarray(query_vector, dtype=np.float32)
    if query.ndim != 1 or chunk_vectors.ndim != 2 or query.shape[0] != chunk_vectors.shape[1]:
        raise ValueError("Embedding dimensions do not match")
    query_norm = float(np.linalg.norm(query))
    if query_norm == 0.0:
        return np.zeros(chunk_vectors.shape[0], dtype=np.float32)
    chunk_norms = np.linalg.norm(chunk_vectors, axis=1)
    chunk_norms[chunk_norms == 0.0] = 1.0
    return (chunk_vectors @ (query / query_norm)) / chunk_norms


def search_kb(kb: dict[str, Any], query_vector: list[float], top_k: int = 5) -> list[dict[str, Any]]:
    """Return the top_k chunks with the highest cosine similarity."""
    chunks = kb.get("chunks", [])
    if not chunks:
        return []
    matrix = np.asarray([chunk["embedding"] for chunk in chunks], dtype=np.float32)
    scores = cosine_scores(query_vector, matrix)
    order = np.argsort(-scores)[: max(1, top_k)]
    results = []
    for index in order:
        results.append({"chunk": chunks[int(index)], "score": float(scores[int(index)])})
    return results
