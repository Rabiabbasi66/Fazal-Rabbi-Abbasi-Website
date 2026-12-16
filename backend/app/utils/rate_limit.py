import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException, Request
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.config import settings
from app.database import get_collection

logger = logging.getLogger(__name__)

# Used only by the isolated test suite (ENVIRONMENT=test). Production and local
# development use MongoDB counters with a TTL index on expires_at.
_MEMORY_COUNTERS: dict[str, tuple[int, datetime]] = {}
_INDEXES_READY = False


def get_client_ip(request: Request) -> str:
    """Resolve the visitor IP, including proxy headers used on Vercel."""
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.split(",")[0].strip()
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _uses_memory_store() -> bool:
    return settings.ENVIRONMENT.lower() == "test"


def reset_rate_limit_state() -> None:
    """Test helper: clear in-memory counters and allow index setup to re-run."""
    global _INDEXES_READY
    _MEMORY_COUNTERS.clear()
    _INDEXES_READY = False


async def ensure_rate_limit_indexes() -> None:
    """Create TTL indexes so expired rate-window and daily counters are removed automatically."""
    global _INDEXES_READY
    if _INDEXES_READY or _uses_memory_store():
        return
    rate_collection = get_collection("rate_limits")
    daily_collection = get_collection("chat_daily_counters")
    if rate_collection is None or daily_collection is None:
        return
    try:
        await asyncio.wait_for(
            asyncio.gather(
                rate_collection.create_index("expires_at", expireAfterSeconds=0, name="ttl_expires_at"),
                daily_collection.create_index("expires_at", expireAfterSeconds=0, name="ttl_expires_at"),
            ),
            timeout=5.0,
        )
        _INDEXES_READY = True
    except Exception as exc:
        logger.warning("Rate limit index setup failed: %s", type(exc).__name__)


def _memory_increment(key: str, expires_at: datetime) -> int:
    now = datetime.now(timezone.utc)
    current = _MEMORY_COUNTERS.get(key)
    count = 1 if current is None or current[1] <= now else current[0] + 1
    _MEMORY_COUNTERS[key] = (count, expires_at)
    return count


async def _increment_counter(collection_name: str, key: str, expires_at: datetime) -> int:
    if _uses_memory_store():
        return _memory_increment(key, expires_at)

    collection = get_collection(collection_name)
    if collection is None:
        raise RuntimeError("database unavailable")

    now = datetime.now(timezone.utc)
    for _ in range(2):
        try:
            document: Any = await asyncio.wait_for(
                collection.find_one_and_update(
                    {"_id": key},
                    {
                        "$inc": {"count": 1},
                        "$setOnInsert": {"created_at": now, "expires_at": expires_at},
                    },
                    upsert=True,
                    return_document=ReturnDocument.AFTER,
                ),
                timeout=5.0,
            )
            return int(document["count"]) if document else 0
        except DuplicateKeyError:
            continue
    raise RuntimeError("counter contention")


async def enforce_rate_limit(request: Request, *, scope: str, limit: int, window_seconds: int = 60) -> None:
    """Fixed-window per-IP limit stored atomically in MongoDB."""
    now = datetime.now(timezone.utc)
    window_start = int(now.timestamp() // window_seconds) * window_seconds
    expires_at = datetime.fromtimestamp(window_start + window_seconds + 60, tz=timezone.utc)
    key = f"{scope}:{get_client_ip(request)}:{window_start}"

    try:
        await ensure_rate_limit_indexes()
        count = await _increment_counter("rate_limits", key, expires_at)
    except Exception as exc:
        logger.error("Rate limit store unavailable: %s", type(exc).__name__)
        raise HTTPException(
            status_code=503,
            detail="Service temporarily unavailable. Please try again later.",
        )

    if count > limit:
        retry_after = max(1, window_seconds - int(now.timestamp()) % window_seconds)
        raise HTTPException(
            status_code=429,
            detail="Too many requests from this IP. Please wait a minute and try again.",
            headers={"Retry-After": str(retry_after)},
        )


async def consume_chat_daily() -> tuple[bool, int]:
    """Atomically increment today's UTC chat counter; documents expire via TTL."""
    now = datetime.now(timezone.utc)
    tomorrow = datetime.combine(now.date() + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc)
    expires_at = tomorrow + timedelta(hours=1)
    key = f"chat_daily:{now.date().isoformat()}"
    try:
        await ensure_rate_limit_indexes()
        count = await _increment_counter("chat_daily_counters", key, expires_at)
    except Exception as exc:
        logger.error("Daily chat counter unavailable: %s", type(exc).__name__)
        raise HTTPException(
            status_code=503,
            detail="The assistant is unavailable right now. Please try again in a moment or use the contact form.",
        )
    return count <= settings.CHAT_DAILY_LIMIT, count
