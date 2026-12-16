# Deploying the Portfolio RAG Chatbot

The chat endpoint lives in the existing FastAPI backend (`backend/`) as `POST /api/chat`, and the frontend widget (`chat.js`) calls `https://fazal-rabbi-abbasi-website-dcbx.vercel.app/api/chat`.

## 1. Get a Gemini API key

1. Open Google AI Studio: https://aistudio.google.com/apikey
2. Create a free API key.
3. Keep it out of git and out of frontend code. Only put it in `backend/.env` locally and in Vercel environment variables.

## 2. Local setup

From the repo root:

```bash
copy backend\.env.example backend\.env
```

Edit `backend/.env` and fill in:

```env
GEMINI_API_KEY=your_real_key_here
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
GEMINI_CHAT_MODEL=gemini-3.5-flash-lite
CHAT_TOP_K=5
CHAT_MAX_INPUT_CHARS=500
CHAT_DAILY_LIMIT=200
CHAT_TIMEOUT_SECONDS=25
CHAT_MAX_OUTPUT_TOKENS=350
```

Model notes (checked in Google AI Studio docs, Dec 2026):
- Embeddings: `gemini-3-embedding-2` is the newest multimodal model; for text-only RAG `gemini-embedding-001` remains available and supports `taskType` (`RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY`). This project defaults to `gemini-embedding-001` at 768 dimensions.
- Chat: `gemini-2.5-flash` is deprecated; Google recommends `gemini-3.5-flash-lite` (stable) or Gemini 4 Hydrogen for new projects. This project defaults to `gemini-3.5-flash-lite`; override with `GEMINI_CHAT_MODEL` if your account has access to a different model.
- Free-tier quotas change; check https://aistudio.google.com/rate-limit for your project's current RPM/RPD. The app's built-in limits (10 requests/minute per IP and `CHAT_DAILY_LIMIT` per day) protect your quota.

Build the knowledge base with Gemini embeddings:

```bash
python ingest.py
```

Check the printed output says `provider=gemini` and `backend/kb.json` exists. (If you run `python ingest.py --provider local` instead, it works offline with keyword-style embeddings, but production quality is better with Gemini embeddings.)

Run the test suite:

```bash
cd backend
venv\Scripts\python.exe -m pytest -q
```

Start the backend locally if you want to try it:

```bash
cd backend
venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Test with curl:

```bash
curl -N -X POST http://127.0.0.1:8000/api/chat -H "Content-Type: application/json" -d "{\"message\":\"What projects has he built?\"}"
```

## 3. Deploy the backend to Vercel

The backend is already deployed on Vercel at `https://fazal-rabbi-abbasi-website-dcbx.vercel.app`. In that Vercel project:

1. Confirm the project Root Directory is `backend` (so `backend/vercel.json` builds `app/main.py`).
2. Open Settings -> Environment Variables and add for Production (and Preview if you use it):
   - `GEMINI_API_KEY` = your key
   - `GEMINI_EMBEDDING_MODEL` = `gemini-embedding-001`
   - `GEMINI_CHAT_MODEL` = `gemini-3.5-flash-lite`
   - `CHAT_TOP_K` = `5`
   - `CHAT_MAX_INPUT_CHARS` = `500`
   - `CHAT_DAILY_LIMIT` = `200`
   - `CHAT_TIMEOUT_SECONDS` = `25`
   - `CHAT_MAX_OUTPUT_TOKENS` = `350`
3. Make sure the regenerated `backend/kb.json` (with `provider: "gemini"`) is committed and pushed together with the backend code, `requirements.txt`, and `app/rag/`, `app/routes/chat.py`.
4. Redeploy the backend project (push to the connected branch or run `vercel --prod` in `backend/`).
5. Check `https://fazal-rabbi-abbasi-website-dcbx.vercel.app/health` returns `{"status":"healthy"}`.
6. Test streaming directly:
   ```bash
   curl -N -X POST https://fazal-rabbi-abbasi-website-dcbx.vercel.app/api/chat \
     -H "Content-Type: application/json" \
     -H "Origin: https://fazal-rabbi-abbasi-website.vercel.app" \
     -d "{\"message\":\"What projects has he built?\"}"
   ```
   You should see `event: token` lines, then `event: sources`, then `event: done`.

### Vercel streaming and size check (checked Dec 2026)

- Vercel's Python runtime documentation states that Python Functions support streaming responses. Our endpoint returns FastAPI `StreamingResponse` with `text/event-stream`, which is the standard streaming response.
- Standard Python bundle limit is 500 MB uncompressed. Runtime packages are fastapi, starlette, pydantic, motor/pymongo, numpy, httpx, aiosmtplib, slowapi and uvicorn; `numpy` is the biggest addition (tens of MB). `kb.json` is under 1 MB. This is well within 500 MB.
- Vercel Hobby function max duration is 300 seconds with Fluid compute; our own chat timeout is 25 seconds, so requests finish long before the platform limit.
- `kb.json` is inside `backend/` (the backend project root) and is loaded from `Path(__file__).resolve().parents[2] / "kb.json"`. Vercel includes project files by default; if you want to confirm bundle contents, temporarily set `VERCEL_ANALYZE_BUILD_OUTPUT=1`.
- No alternative host is needed. If you ever move off Vercel, deploy `backend/` to any Python ASGI host with SSE support using `uvicorn app.main:app --host 0.0.0.0 --port $PORT`; re-check that host's current free-tier limits before choosing it.

## 4. Deploy the frontend

The static site is a separate Vercel deployment at `https://fazal-rabbi-abbasi-website.vercel.app/`. Push the updated `index.html`, `style.css`, and `chat.js`; Vercel serves them as static files. `chat.js` already points to `/api/chat` on the backend URL above, and the backend CORS already allows the portfolio domains and preview domains.

## 5. Post-deploy verification

Run the 10 manual checks in `docs/RAG_EXPLAINED.md` (Phase 8). Only after all pass should the site copy and CV mention the live RAG assistant.

## Security notes

- Never commit `backend/.env`; it is already in `.gitignore`. Commit only `backend/.env.example`.
- Never put `GEMINI_API_KEY` in `index.html`, `chat.js`, `main.js` or any public env var (no `NEXT_PUBLIC_`/`VITE_` style exposure). The browser only talks to our backend.
- Chat logs go to MongoDB collection `chat_logs` without IP addresses or headers. The contact collection `"contacts"` is unchanged.
