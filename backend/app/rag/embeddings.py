"""Embedding providers: Gemini in production, a deterministic local hashing
embedder for offline tests and local development.

Both return L2-normalised vectors so cosine similarity is a simple dot product.
The provider used to build kb.json is stored in its meta block, and the same
provider must be used to embed incoming questions.
"""
from __future__ import annotations

import hashlib
import re
from typing import List

import httpx
import numpy as np

LOCAL_PROVIDER = "local-hash"
GEMINI_PROVIDER = "gemini"
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
DEFAULT_EMBEDDING_DIMENSIONS = 768

_WORD_RE = re.compile(r"[a-z0-9]+")

_STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "am", "do", "does",
    "did", "has", "have", "had", "he", "she", "his", "her", "him", "they", "their",
    "it", "its", "i", "you", "your", "we", "our", "what", "which", "who", "whom",
    "when", "where", "why", "how", "can", "could", "would", "should", "will",
    "shall", "may", "might", "must", "of", "in", "on", "at", "to", "for", "with",
    "about", "as", "by", "from", "and", "or", "but", "not", "no", "if", "then",
    "than", "so", "that", "this", "these", "those", "there", "here", "fazal",
    "fazal-e-rabbi", "abbasi", "rabi", "s", "t", "tell", "me", "please",
}


class EmbeddingError(RuntimeError):
    """Raised when an embedding cannot be produced."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


def normalize(vector: np.ndarray) -> np.ndarray:
    norm = float(np.linalg.norm(vector))
    if norm == 0.0:
        return vector.astype(np.float32)
    return (vector / norm).astype(np.float32)


def _stem(word: str) -> str:
    if len(word) > 5 and word.endswith("ing"):
        return word[:-3]
    if len(word) > 4 and word.endswith("ed"):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def _features(text: str) -> list[tuple[str, float]]:
    raw_words = _WORD_RE.findall(text.lower())
    words = [word for word in raw_words if word not in _STOPWORDS]
    features: list[tuple[str, float]] = []
    for word in words:
        features.append((f"w:{word}", 1.0))
        stem = _stem(word)
        if stem != word:
            features.append((f"w:{stem}", 0.7))
    for a, b in zip(words, words[1:]):
        features.append((f"b:{a}_{b}", 0.5))
    return features


def build_local_vocab(texts: list[str]) -> dict[str, int]:
    """Collect every local feature from the corpus into a fixed index map."""
    features: set[str] = set()
    for text in texts:
        features.update(feature for feature, _ in _features(text))
    return {feature: index for index, feature in enumerate(sorted(features))}


def local_embed(
    text: str,
    dimensions: int = DEFAULT_EMBEDDING_DIMENSIONS,
    vocab: dict[str, int] | None = None,
) -> List[float]:
    """Offline bag-of-words embedding. Uses a stored vocab when available,
    otherwise falls back to feature hashing (no network, no API key)."""
    if vocab is not None:
        vector = np.zeros(len(vocab), dtype=np.float32)
        for feature, weight in _features(text):
            index = vocab.get(feature)
            if index is not None:
                vector[index] += weight
        return normalize(vector).tolist()

    vector = np.zeros(dimensions, dtype=np.float32)
    for feature, weight in _features(text):
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, "big")
        index = value % dimensions
        sign = 1.0 if (value >> 63) & 1 else -1.0
        vector[index] += sign * weight
    return normalize(vector).tolist()


async def gemini_embed(
    text: str,
    *,
    api_key: str,
    model: str = DEFAULT_EMBEDDING_MODEL,
    task_type: str = "RETRIEVAL_QUERY",
    dimensions: int = DEFAULT_EMBEDDING_DIMENSIONS,
    timeout: float = 15.0,
    client: httpx.AsyncClient | None = None,
) -> List[float]:
    """Call Gemini embedContent over REST and return a normalised vector."""
    if not api_key:
        raise EmbeddingError("GEMINI_API_KEY is not set")

    url = f"{GEMINI_API_BASE}/models/{model}:embedContent"
    payload = {
        "model": f"models/{model}",
        "content": {"parts": [{"text": text}]},
        "taskType": task_type,
        "outputDimensionality": dimensions,
    }
    headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}

    async def _request(http: httpx.AsyncClient) -> httpx.Response:
        timeout_config = httpx.Timeout(timeout, connect=5.0)
        return await http.post(url, headers=headers, json=payload, timeout=timeout_config)

    try:
        if client is not None:
            response = await _request(client)
        else:
            async with httpx.AsyncClient() as http:
                response = await _request(http)
    except httpx.TimeoutException as exc:
        raise EmbeddingError("Embedding request timed out") from exc
    except httpx.HTTPError as exc:
        raise EmbeddingError("Embedding request failed") from exc

    if response.status_code != 200:
        raise EmbeddingError(
            f"Embedding API returned {response.status_code}",
            status_code=response.status_code,
        )

    try:
        values = response.json()["embedding"]["values"]
    except (KeyError, TypeError, ValueError) as exc:
        raise EmbeddingError("Unexpected embedding response") from exc

    vector = np.array(values, dtype=np.float32)
    return normalize(vector).tolist()


async def embed_for_kb(
    text: str,
    kb: dict,
    *,
    task_type: str,
    api_key: str = "",
    timeout: float = 15.0,
    client: httpx.AsyncClient | None = None,
) -> List[float]:
    """Embed text with the provider recorded in kb.json meta."""
    meta = kb.get("meta", {})
    provider = meta.get("provider", LOCAL_PROVIDER)
    dimensions = int(meta.get("dimensions", DEFAULT_EMBEDDING_DIMENSIONS))
    if provider == LOCAL_PROVIDER:
        vocab = meta.get("local_vocab")
        if vocab:
            dimensions = len(vocab)
        return local_embed(text, dimensions, vocab=vocab)
    if provider == GEMINI_PROVIDER:
        return await gemini_embed(
            text,
            api_key=api_key,
            model=meta.get("embedding_model", DEFAULT_EMBEDDING_MODEL),
            task_type=task_type,
            dimensions=dimensions,
            timeout=timeout,
            client=client,
        )
    raise EmbeddingError(f"Unknown embedding provider: {provider}")
