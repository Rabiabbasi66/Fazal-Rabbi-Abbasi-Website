"""Build kb.json from the markdown files in /knowledge.

Run from the repo root:
    python ingest.py                 # uses Gemini when GEMINI_API_KEY is set
    python ingest.py --provider local  # offline deterministic embeddings

Safe to re-run: it rebuilds kb.json from scratch and writes it atomically.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

try:
    from dotenv import load_dotenv

    load_dotenv(BACKEND / ".env")
except Exception:
    pass

from app.rag.embeddings import (  # noqa: E402
    DEFAULT_EMBEDDING_DIMENSIONS,
    DEFAULT_EMBEDDING_MODEL,
    GEMINI_PROVIDER,
    LOCAL_PROVIDER,
    build_local_vocab,
    gemini_embed,
    local_embed,
)

KNOWLEDGE_DIR = ROOT / "knowledge"
DEFAULT_OUT = BACKEND / "kb.json"
TARGET_TOKENS = 400
MAX_TOKENS = 500
OVERLAP_TOKENS = 50
GEMINI_MIN_SCORE = 0.5
LOCAL_MIN_SCORE = 0.08
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")


def estimate_tokens(text: str) -> int:
    """Rough token estimate: words * 1.33 (good enough for short English docs)."""
    return math.ceil(len(text.split()) * 1.33)


def split_text(text: str, max_tokens: int = MAX_TOKENS, overlap_tokens: int = OVERLAP_TOKENS) -> list[str]:
    """Keep short sections whole; split long ones into ~400-token windows with 50-token overlap."""
    text = text.strip()
    if not text:
        return []
    if estimate_tokens(text) <= max_tokens:
        return [text]

    words = text.split()
    target_words = max(1, int(TARGET_TOKENS / 1.33))
    overlap_words = max(0, int(overlap_tokens / 1.33))
    chunks: list[str] = []
    start = 0
    while start < len(words):
        end = min(len(words), start + target_words)
        chunk = " ".join(words[start:end]).strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(words):
            break
        start = max(start + 1, end - overlap_words)
    return chunks


def parse_knowledge_file(path: Path) -> list[dict]:
    """Split a markdown file by its ## (or deeper) headings."""
    lines = path.read_text(encoding="utf-8").splitlines()
    title = path.stem
    sections: list[dict] = []
    current: dict | None = None

    def flush() -> None:
        nonlocal current
        if current is not None:
            body = "\n".join(current["lines"]).strip()
            if body:
                sections.append({"heading": current["heading"], "body": body})
            current = None

    for line in lines:
        match = HEADING_RE.match(line)
        if match:
            level = len(match.group(1))
            heading = match.group(2).strip()
            if level == 1 and not sections and current is None:
                title = heading
                continue
            flush()
            current = {"heading": heading, "lines": []}
        elif current is not None:
            current["lines"].append(line)
    flush()
    return [{"source": path.name, "title": title, **section} for section in sections]


async def embed_chunks(
    chunks: list[dict],
    provider: str,
    model: str,
    dimensions: int,
    api_key: str,
) -> tuple[dict[str, int] | None, int]:
    if provider == LOCAL_PROVIDER:
        vocab = build_local_vocab([chunk["embedding_text"] for chunk in chunks])
        for chunk in chunks:
            chunk["embedding"] = local_embed(chunk["embedding_text"], vocab=vocab)
        return vocab, len(vocab)

    semaphore = asyncio.Semaphore(5)

    async def one(chunk: dict) -> None:
        async with semaphore:
            last_error: Exception | None = None
            for _ in range(3):
                try:
                    chunk["embedding"] = await gemini_embed(
                        chunk["embedding_text"],
                        api_key=api_key,
                        model=model,
                        task_type="RETRIEVAL_DOCUMENT",
                        dimensions=dimensions,
                        timeout=20.0,
                    )
                    return
                except Exception as exc:
                    last_error = exc
                    await asyncio.sleep(1.0)
            raise RuntimeError(f"Embedding failed for {chunk['source']} / {chunk['heading']}: {last_error}")

    await asyncio.gather(*(one(chunk) for chunk in chunks))
    return None, dimensions


async def build(knowledge_dir: Path, out_path: Path, requested_provider: str) -> dict:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if requested_provider == "gemini" and not api_key:
        raise SystemExit("GEMINI_API_KEY is not set. Add it to backend/.env or the environment, or use --provider local.")
    if requested_provider == "local":
        provider = LOCAL_PROVIDER
    elif requested_provider == "gemini":
        provider = GEMINI_PROVIDER
    else:
        provider = GEMINI_PROVIDER if api_key else LOCAL_PROVIDER

    model = os.getenv("GEMINI_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL).strip() or DEFAULT_EMBEDDING_MODEL
    dimensions = DEFAULT_EMBEDDING_DIMENSIONS

    files = sorted(knowledge_dir.glob("*.md"))
    if not files:
        raise SystemExit(f"No markdown files found in {knowledge_dir}")

    chunks: list[dict] = []
    for path in files:
        for section in parse_knowledge_file(path):
            pieces = split_text(section["body"])
            for index, piece in enumerate(pieces):
                chunks.append(
                    {
                        "id": f"{path.stem}:{len(chunks)}",
                        "source": section["source"],
                        "heading": section["heading"],
                        "chunk_index": index,
                        "text": piece,
                        "embedding_text": f"{section['heading']}\n{piece}",
                        "tokens_estimate": estimate_tokens(piece),
                    }
                )

    local_vocab, dimensions = await embed_chunks(chunks, provider, model, dimensions, api_key)

    for chunk in chunks:
        chunk.pop("embedding_text", None)

    meta = {
        "version": 1,
        "provider": provider,
        "embedding_model": model if provider == GEMINI_PROVIDER else LOCAL_PROVIDER,
        "dimensions": dimensions,
        "task_types": {
            "document": "RETRIEVAL_DOCUMENT",
            "query": "RETRIEVAL_QUERY",
        },
        "chunk_target_tokens": TARGET_TOKENS,
        "chunk_max_tokens": MAX_TOKENS,
        "chunk_overlap_tokens": OVERLAP_TOKENS,
        "min_score": GEMINI_MIN_SCORE if provider == GEMINI_PROVIDER else LOCAL_MIN_SCORE,
        "chunk_count": len(chunks),
        "sources": [path.name for path in files],
    }
    if local_vocab is not None:
        meta["local_vocab"] = local_vocab

    kb = {"meta": meta, "chunks": chunks}

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(out_path.suffix + ".tmp")
    tmp_path.write_text(json.dumps(kb, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp_path.replace(out_path)
    return kb


def main() -> None:
    parser = argparse.ArgumentParser(description="Build kb.json from /knowledge markdown files.")
    parser.add_argument("--provider", choices=["auto", "gemini", "local"], default="auto")
    parser.add_argument("--knowledge", type=Path, default=KNOWLEDGE_DIR)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    kb = asyncio.run(build(args.knowledge, args.out, args.provider))
    meta = kb["meta"]
    print(f"Wrote {args.out} ({meta['chunk_count']} chunks, provider={meta['provider']})")
    for source in meta["sources"]:
        count = sum(1 for chunk in kb["chunks"] if chunk["source"] == source)
        print(f"  {source}: {count} chunk(s)")


if __name__ == "__main__":
    main()
