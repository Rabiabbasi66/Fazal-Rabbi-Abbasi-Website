# Deployment and Production Operations

The chatbot lives in the FastAPI backend (`backend/`) as `POST /api/chat`; the contact form uses `POST /contact`. The static frontend (`chat.js`, `main.js`) calls `https://fazal-rabbi-abbasi-website-dcbx.vercel.app`.

## 1. Get a Gemini API key

1. Open Google AI Studio: https://aistudio.google.com/apikey
2. Create a free API key.
3. Keep it out of git and out of frontend code. Put it only in `backend/.env` locally and in Vercel environment variables (backend project).

## 2. Environment variables

Copy `backend/.env.example` to `backend/.env` for local development. The same names are configured in the **Vercel backend project** (`fazal-rabbi-abbasi-website-dcbx`) under Settings -> Environment Variables for Production (and Preview only if you use preview deployments).

| Variable | Purpose | Production default / notes |
|---|---|---|
| `MONGODB_URL` | MongoDB Atlas connection string | Must be set. Use a dedicated least-privilege user (read/write on `portfolio_db`, not `atlasAdmin`); never commit it. |
| `DATABASE_NAME` | Database name | `portfolio_db` |
| `SECRET_KEY` | JWT signing secret | Must be set; at least 32 random characters. Code rejects empty/weak values. |
| `ALGORITHM` | JWT algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime | `30` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime | `7` |
| `ENVIRONMENT` | Runtime mode | `production`; set `development` locally to allow localhost CORS origins |
| `DEBUG` | Debug mode / API docs | `false`; docs are disabled unless true |
| `CORS_ORIGINS` | Optional comma-separated override | Leave empty. Production allows only `https://fazal-rabbi-abbasi-website.vercel.app`; localhost origins are added only in development. |
| `SMTP_HOST` / `SMTP_PORT` | SMTP server | `smtp.gmail.com` / `587` |
| `SMTP_USER` / `SMTP_PASSWORD` | SMTP credentials (Gmail app password) | Set in env vars only |
| `SMTP_FROM` | From address | Usually same as `SMTP_USER` |
| `ADMIN_EMAIL` | Contact notification recipient | Set to the owner's inbox |
| `GEMINI_API_KEY` | Gemini embeddings and chat | Set in env vars only; never expose to frontend |
| `GEMINI_EMBEDDING_MODEL` | Embedding model | `gemini-embedding-001` (768 dimensions) |
| `GEMINI_CHAT_MODEL` | Chat model | `gemini-3.5-flash-lite` |
| `CHAT_TOP_K` | Retrieved chunks per question | `5` |
| `CHAT_MAX_INPUT_CHARS` | Max visible input length | `500` |
| `CHAT_DAILY_LIMIT` | Global daily chat cap (UTC day) | `200` |
| `CHAT_TIMEOUT_SECONDS` | Gemini chat timeout | `25` |
| `CHAT_MAX_OUTPUT_TOKENS` | Max answer length | `350` |

Frontend variables: none. No API keys or private URLs are placed in `index.html`, `main.js`, `chat.js` or any public build output.

## 3. Local setup, ingest and tests

From `backend/`:

```bash
python -m venv venv
venv\\Scripts\\python.exe -m pip install -r requirements-dev.txt
venv\\Scripts\\python.exe -m pytest -q
venv\\Scripts\\python.exe -m uvicorn app.main:app --reload --port 8000
```

Build the knowledge base after editing `knowledge/*.md` (repo root, key loaded from `backend/.env` or the environment; nothing secret is printed):

```bash
python ingest.py
```

Confirm the output says `provider=gemini` and `backend/kb.json` is updated. Commit the knowledge files and `backend/kb.json` together.

### Model notes (checked in Google AI Studio docs, Dec 2026)

- Embeddings: `gemini-3-embedding-2` is the newest multimodal model; for text-only RAG `gemini-embedding-001` remains available and supports `taskType` (`RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY`). This project defaults to `gemini-embedding-001` at 768 dimensions.
- Chat: `gemini-2.5-flash` is deprecated; Google recommends `gemini-3.5-flash-lite` (stable) or Gemini 4 Hydrogen for new projects. This project defaults to `gemini-3.5-flash-lite`; override with `GEMINI_CHAT_MODEL` if needed.
- Free-tier quotas change; check https://aistudio.google.com/rate-limit for the project's current RPM/RPD. In Google AI Studio / Google Cloud Billing, set a budget alert (for example at 50%, 90% and 100%) for the API project.

### Rate limits and persistent counters

- Per-IP limits: contact form 5 requests/minute; chat 10 requests/minute. Implemented with atomic MongoDB counters in collection `rate_limits` using a fixed window key `scope:ip:window_start`.
- Global chat cap: `CHAT_DAILY_LIMIT` per UTC day in collection `chat_daily_counters` (`chat_daily:YYYY-MM-DD`).
- Both collections have a TTL index on `expires_at` (`expireAfterSeconds: 0`), created lazily on startup/first use, so counters survive serverless cold starts and clean themselves up.
- Only the pytest environment (`ENVIRONMENT=test`) uses an in-memory limiter so tests stay offline.

## 4. Deploy the backend to Vercel

The backend project is `https://fazal-rabbi-abbasi-website-dcbx.vercel.app`.

1. Confirm Root Directory is `backend` so `backend/vercel.json` builds `app/main.py`.
2. Add all backend environment variables listed above for Production (and Preview if used).
3. Ensure `backend/kb.json` with `provider: "gemini"` is committed, together with `requirements.txt`, `app/rag/`, `app/routes/chat.py` and `app/routes/contact.py`.
4. Push to `main` (or run `vercel --prod` in `backend/`).
5. Verify `GET https://fazal-rabbi-abbasi-website-dcbx.vercel.app/health` returns `{"status":"healthy","database":"connected"}` (503 if MongoDB is unreachable).
6. Verify CORS: preflight from `Origin: https://fazal-rabbi-abbasi-website.vercel.app` is allowed; other origins and localhost are rejected in production.
7. Test streaming:
   ```bash
   curl -N -X POST https://fazal-rabbi-abbasi-website-dcbx.vercel.app/api/chat \
     -H "Content-Type: application/json" \
     -H "Origin: https://fazal-rabbi-abbasi-website.vercel.app" \
     -d "{\"message\":\"What projects has he built?\"}"
   ```
   Expect `event: token` lines, then `event: sources`, then `event: done`.
8. Test contact validation and a real form submission; check MongoDB `contacts` and `chat_logs` metadata collections.

### Vercel streaming and size notes (Dec 2026)

- Vercel Python Functions support streaming responses; `StreamingResponse` with `text/event-stream` is used.
- The Python bundle is well under the 500 MB uncompressed limit; `kb.json` is under 1 MB.
- Hobby function max duration is 300 seconds; chat timeout is 25 seconds.
- Backend response security headers include `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'; base-uri 'none'`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Strict-Transport-Security`, `X-Frame-Options: DENY` and `Permissions-Policy`.

## 5. Deploy the frontend

The static site is a separate Vercel project at `https://fazal-rabbi-abbasi-website.vercel.app/`. Push `index.html`, `style.css`, `main.js`, `chat.js`, `three-scene.js`, `robots.txt`, `sitemap.xml`, `vercel.json` and the CV PDF. Vercel serves them as static files.

- `vercel.json` adds Content-Security-Policy (allowing self, inline styles/scripts used by the page, `cdn.jsdelivr.net` for Three.js, GitHub avatars, `api.github.com` and the backend origin), HSTS, nosniff, Referrer-Policy, X-Frame-Options and Permissions-Policy.
- `robots.txt` and `sitemap.xml` point to the canonical URL.
- The CV download link serves `Fazal_Rabbi_Abbasi_CV.pdf`.
- Three.js is loaded only on wide screens with a fine pointer and without reduced motion/save-data, so mobile does not pay its JavaScript cost.

## 6. Security and operations notes

- Never commit `backend/.env`; it is ignored along with `.env.*` (except `.env.example`), keys and build output. Commit only `backend/.env.example` with placeholders.
- Never put `GEMINI_API_KEY` or any secret in `index.html`, `chat.js`, `main.js` or any public env var (no `NEXT_PUBLIC_`/`VITE_` exposure). The browser only talks to the backend.
- `/health` performs a MongoDB ping with a 3-second timeout and is suitable for an external uptime monitor.
- Uptime monitoring: use a free service such as UptimeRobot or Better Stack for the site root and the backend `/health` endpoint.
- Chat failure visibility: Vercel function logs show warnings by exception type/status only (no raw errors, keys, question text or IPs). MongoDB `chat_logs` stores `kind`, `top_source`, `top_score`, `question_length`, `created_at` per request.
- Prompt-injection guard covers ignore/disregard instructions, prompt reveal, role-play/DAN, base64-encoded attempts, zero-width obfuscation and multi-turn follow-ups. Refusals return a fixed message without calling Gemini or retrieval.
- Contact email HTML escapes all submitted fields; SMTP delivery has a 15-second hard timeout and failures never leak exception details or block the stored message.
- MongoDB Atlas: confirm the app user has read/write on `portfolio_db` only, the connection string is set only in env vars, and Network Access is restricted (for example Vercel/static egress or approved IPs) rather than `0.0.0.0/0` unless required.
