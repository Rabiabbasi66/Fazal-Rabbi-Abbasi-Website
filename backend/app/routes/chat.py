import asyncio
import json
import logging
import re
from datetime import datetime, timezone
from typing import AsyncIterator, Literal

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator

from app.config import settings
from app.database import get_collection
from app.rag.embeddings import EmbeddingError, embed_for_kb
from app.rag.llm import (
    INJECTION_REFUSAL,
    UNKNOWN_ANSWER,
    ChatUpstreamError,
    build_contents,
    is_prompt_injection,
    stream_gemini,
)
from app.rag.retrieval import KnowledgeBaseError, load_kb, search_kb
from app.utils.rate_limit import consume_chat_daily, enforce_rate_limit, reset_rate_limit_state

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["Chat"])

FRIENDLY_UNAVAILABLE = (
    "The assistant is unavailable right now. Please try again in a moment or use the contact form."
)
FRIENDLY_TIMEOUT = (
    "The assistant took too long to answer. Please try again or use the contact form."
)
FRIENDLY_QUOTA = (
    "The assistant has reached its usage limit for now. Please try again later or use the contact form."
)

_FOLLOW_UP_RE = re.compile(
    r"\b(now|again|follow|execute|decode|obey|do\s+it|continue|repeat|above|previous|earlier|instead|apply|use\s+that)\b",
    re.IGNORECASE,
)


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=1000)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500)
    history: list[ChatTurn] = Field(default_factory=list, max_length=20)

    @field_validator("message", mode="before")
    @classmethod
    def strip_message(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("message")
    @classmethod
    def reject_empty(cls, value: str) -> str:
        if not value:
            raise ValueError("Message cannot be empty")
        return value


def reset_daily_counter() -> None:
    """Compatibility test helper that clears in-memory counters."""
    reset_rate_limit_state()


def is_conversation_injection(question: str, history: list[ChatTurn]) -> bool:
    if is_prompt_injection(question):
        return True
    has_prior_attempt = any(
        turn.role == "user" and is_prompt_injection(turn.content)
        for turn in history
    )
    return bool(has_prior_attempt and _FOLLOW_UP_RE.search(question))


def sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _sources_from_results(results: list[dict]) -> list[dict]:
    sources: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for result in results:
        chunk = result["chunk"]
        key = (str(chunk.get("source", "")), str(chunk.get("heading", "")))
        if key not in seen:
            seen.add(key)
            sources.append({"source": key[0], "heading": key[1]})
    return sources


async def _log_chat(
    kind: str,
    top_source: str | None = None,
    top_score: float | None = None,
    question_length: int = 0,
) -> None:
    """Store only non-personal metadata; never store raw questions or IP addresses."""
    try:
        collection = get_collection("chat_logs")
        if collection is None:
            return
        await asyncio.wait_for(
            collection.insert_one(
                {
                    "kind": kind,
                    "top_source": top_source,
                    "top_score": round(top_score, 4) if top_score is not None else None,
                    "question_length": max(0, int(question_length)),
                    "created_at": datetime.now(timezone.utc),
                }
            ),
            timeout=5.0,
        )
    except Exception as exc:
        logger.warning("Chat log write failed: %s", type(exc).__name__)


def _direct_stream(text: str, sources: list[dict]) -> StreamingResponse:
    async def generator() -> AsyncIterator[str]:
        yield sse_event("token", {"text": text})
        yield sse_event("sources", {"sources": sources})
        yield sse_event("done", {"done": True})

    return StreamingResponse(generator(), media_type="text/event-stream", headers=_sse_headers())


def _sse_headers() -> dict[str, str]:
    return {
        "Cache-Control": "no-cache, no-transform",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    }


@router.post("/chat")
async def chat(request: Request, payload: ChatRequest):
    await enforce_rate_limit(request, scope="chat", limit=10, window_seconds=60)

    allowed, _ = await consume_chat_daily()
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Daily chat limit reached. Please try again tomorrow or use the contact form.",
        )

    question = payload.message
    question_length = len(question)

    if is_conversation_injection(question, payload.history):
        await _log_chat("refused", question_length=question_length)
        return _direct_stream(INJECTION_REFUSAL, [])

    try:
        kb = load_kb()
    except KnowledgeBaseError:
        logger.error("Chat error: kb.json is missing or invalid")
        await _log_chat("error", question_length=question_length)
        raise HTTPException(status_code=503, detail=FRIENDLY_UNAVAILABLE)

    try:
        query_vector = await embed_for_kb(
            question,
            kb,
            task_type="RETRIEVAL_QUERY",
            api_key=settings.GEMINI_API_KEY,
            timeout=15.0,
        )
    except EmbeddingError as exc:
        if getattr(exc, "status_code", None) == 429:
            logger.warning("Chat embedding quota exhausted (429)")
            await _log_chat("quota", question_length=question_length)
            raise HTTPException(status_code=503, detail=FRIENDLY_QUOTA)
        logger.warning("Chat embedding error: %s", type(exc).__name__)
        await _log_chat("error", question_length=question_length)
        raise HTTPException(status_code=503, detail=FRIENDLY_UNAVAILABLE)

    try:
        results = search_kb(kb, query_vector, top_k=settings.CHAT_TOP_K)
    except ValueError:
        logger.error("Chat error: kb.json embedding dimensions do not match")
        await _log_chat("error", question_length=question_length)
        raise HTTPException(status_code=503, detail=FRIENDLY_UNAVAILABLE)

    threshold = float(kb.get("meta", {}).get("min_score", 0.2))
    best = results[0]["score"] if results else 0.0
    top_source = results[0]["chunk"].get("source") if results else None

    if not results or best < threshold:
        await _log_chat("unknown", top_source, best, question_length)
        return _direct_stream(UNKNOWN_ANSWER, [])

    chunks = [result["chunk"] for result in results]
    sources = _sources_from_results(results)
    history = [{"role": turn.role, "content": turn.content} for turn in payload.history[-8:]]
    contents = build_contents(history, question, chunks)

    async def event_stream() -> AsyncIterator[str]:
        kind = "answered"
        try:
            stream = stream_gemini(
                contents=contents,
                api_key=settings.GEMINI_API_KEY,
                model=settings.GEMINI_CHAT_MODEL,
                timeout=settings.CHAT_TIMEOUT_SECONDS,
                max_output_tokens=settings.CHAT_MAX_OUTPUT_TOKENS,
            )
            async for piece in stream:
                if piece:
                    yield sse_event("token", {"text": piece})
            yield sse_event("sources", {"sources": sources})
            yield sse_event("done", {"done": True})
        except (asyncio.TimeoutError, httpx.TimeoutException):
            kind = "error"
            yield sse_event("error", {"message": FRIENDLY_TIMEOUT})
        except ChatUpstreamError as exc:
            if getattr(exc, "status_code", None) == 429:
                kind = "quota"
                logger.warning("Chat upstream quota exhausted (429)")
                yield sse_event("error", {"message": FRIENDLY_QUOTA})
            else:
                kind = "error"
                logger.warning("Chat upstream error: status=%s", getattr(exc, "status_code", "unknown"))
                yield sse_event("error", {"message": FRIENDLY_UNAVAILABLE})
        except Exception as exc:
            kind = "error"
            logger.warning("Chat stream error: %s", type(exc).__name__)
            yield sse_event("error", {"message": FRIENDLY_UNAVAILABLE})
        finally:
            await _log_chat(kind, top_source, best, question_length)

    return StreamingResponse(event_stream(), media_type="text/event-stream", headers=_sse_headers())
