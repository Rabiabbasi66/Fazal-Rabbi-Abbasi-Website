import os

os.environ["GEMINI_API_KEY"] = ""
os.environ["ENVIRONMENT"] = "test"
os.environ.setdefault("CHAT_DAILY_LIMIT", "200")

import pytest

from app.config import settings
from app.rag.embeddings import build_local_vocab, local_embed
from app.routes import chat as chat_module
from app.routes.chat import reset_daily_counter
from app.utils.rate_limit import reset_rate_limit_state

_TEST_CHUNKS = [
    {
        "source": "projects.md",
        "heading": "DevOps Monitor Pro",
        "text": "Fazal has built DevOps Monitor Pro, AgriScan 3D and an AI Chat Application.",
    },
    {
        "source": "skills.md",
        "heading": "Tech stack overview",
        "text": "Fazal's tech stack includes Python, FastAPI, React, JavaScript, MongoDB, Docker and Git.",
    },
    {
        "source": "contact.md",
        "heading": "Availability",
        "text": "Fazal lives in Abbottabad and is open to internships and entry-level roles.",
    },
]

_VOCAB = build_local_vocab([chunk["text"] for chunk in _TEST_CHUNKS])
_TEST_KB = {
    "meta": {
        "provider": "local-hash",
        "embedding_model": "local-hash",
        "dimensions": len(_VOCAB),
        "min_score": 0.08,
        "local_vocab": _VOCAB,
    },
    "chunks": [
        {
            **chunk,
            "embedding": local_embed(chunk["text"], dimensions=len(_VOCAB), vocab=_VOCAB),
        }
        for chunk in _TEST_CHUNKS
    ],
}


async def _fake_embed_for_kb(text, kb, *, task_type="RETRIEVAL_QUERY", api_key="", timeout=15.0, client=None):
    vocab = kb["meta"]["local_vocab"]
    return local_embed(text, dimensions=len(vocab), vocab=vocab)


@pytest.fixture(autouse=True)
def reset_chat_state(monkeypatch):
    reset_rate_limit_state()
    reset_daily_counter()
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    monkeypatch.setattr(settings, "CHAT_DAILY_LIMIT", 200)
    monkeypatch.setattr(chat_module, "load_kb", lambda: _TEST_KB)
    monkeypatch.setattr(chat_module, "embed_for_kb", _fake_embed_for_kb)
    yield
    reset_rate_limit_state()
    reset_daily_counter()
