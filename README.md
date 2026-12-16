# Fazal-E-Rabbi Abbasi

**Full Stack Web Developer & AI Engineer**

<p align="left">
  <a href="https://fazal-rabbi-abbasi-website.vercel.app/"><img src="https://img.shields.io/badge/Portfolio-Live-0f766e?style=flat-square&logo=vercel&logoColor=white" alt="Live portfolio"></a>
  <a href="https://github.com/Rabiabbasi66"><img src="https://img.shields.io/badge/GitHub-Rabiabbasi66-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
  <a href="https://www.linkedin.com/in/fazal-e-rabbi-abbasi-a0200a443/"><img src="https://img.shields.io/badge/LinkedIn-Fazal--E--Rabbi%20Abbasi-0A66C2?style=flat-square&logo=linkedin&logoColor=white" alt="LinkedIn"></a>
  <a href="mailto:rabif1820@gmail.com"><img src="https://img.shields.io/badge/Email-rabif1820%40gmail.com-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>
</p>

I am a Full Stack Web Developer and AI Engineer, and a final-year (8th semester) BS Software Engineering student at Sarhad University of Science & IT, Peshawar (2023 to 2027). I build production-level web apps, working across Python, React, FastAPI, REST APIs, MongoDB, MySQL, Redis, Linux, Docker and CI/CD with GitHub Actions. I also know Flutter and React Native, though I have not shipped a mobile app yet. I am open to internships and entry-level roles, on-site in Abbottabad or remote.

Based in Abbottabad, Pakistan. Languages: English, Urdu.

---

## About

I build production-level web applications end to end, from responsive interfaces in HTML, CSS, JavaScript and React to APIs with FastAPI and data layers in MongoDB, MySQL and Redis. I also know Flutter and React Native, and I package and ship with Docker, Nginx, GitHub Actions, Vercel, Netlify, Streamlit and Modal.

On the AI side, I understand how LLMs work — tokens, next-token prediction, context windows and hallucination — and work with prompt engineering. I built and deployed a RAG-based portfolio chatbot, though I still do not list RAG as a skill. I use AI tools to design, code, debug and review faster while I own the architecture and verify the result.

### Quick facts

| | |
|---|---|
| **Education** | BS Software Engineering, Sarhad University of Science & IT, Peshawar |
| **Study period** | 2023 to 2027 |
| **Current stage** | 8th semester, final year |
| **Focus** | Full Stack Web Development and AI Engineering |
| **Availability** | Internships and entry-level roles, on-site in Abbottabad or remote |
| **Languages** | English, Urdu |
| **Location** | Abbottabad, Pakistan |

---

## Featured projects

### DevOps Monitor Pro

**Infrastructure monitoring and alerting for Windows servers.**

A production-oriented monitoring platform built around a packaged Windows agent. The agent reports CPU, memory, disk, network, uptime and top-process metrics every 30 seconds to a FastAPI and MongoDB backend. A Streamlit dashboard provides live charts, server health states, threshold alerts, incident management and email notifications, with JWT authentication and WebSocket updates.

- Windows agent with one-time enrollment, automatic reconnection and an installer
- Alert lifecycle with acknowledge, resolve and reopen actions, plus offline detection
- Email notifications with verified recipients and configurable severity filters
- Docker Compose setup and GitHub Actions CI, including an 83-test backend suite

**Stack:** Python, FastAPI, MongoDB, Streamlit, WebSockets, JWT, Docker, GitHub Actions, psutil, PyInstaller, Inno Setup.

**Links:** [Live dashboard](https://devops-monitor-pro-ncfzbp7999gwequkrpd4ad.streamlit.app/) · [API health](https://devops-monitor-pro.vercel.app/health) · [GitHub repository](https://github.com/Rabiabbasi66/devops-monitor-pro) · [Windows agent](https://github.com/Rabiabbasi66/devops-monitor-pro/releases/latest/download/DevOpsMonitorAgent-Setup.exe)

The Streamlit dashboard may ask you to sign in. The API health endpoint is public.

---

### AgriScan 3D

**AI-assisted drone crop surveying in an interactive 3D field.**

A full-stack final-year project that models a drone crop survey. A user uploads a crop image, a YOLOv8 classifier returns the detected crop, disease and confidence, and the result is projected onto a Three.js farm as a marker tied to the drone's capture position. Signed-in users get persisted prediction history and field analytics; anonymous scans still work.

- React and Vite frontend with a Three.js farm, virtual drone and scan report
- YOLOv8 classification through a FastAPI backend and a remote classifier service
- MongoDB persistence, JWT authentication and owner-scoped prediction history
- Docker-based backend and Vercel frontend deployment

**Stack:** React 18, Vite, Three.js, Tailwind CSS, JavaScript, FastAPI, Python, YOLOv8, MongoDB, JWT, Docker, Vercel.

**Links:** [Live demo](https://agriscan-3d.vercel.app/) · [Frontend repository](https://github.com/Rabiabbasi66/Agriscan-3D-frontend) · [Backend repository](https://github.com/Rabiabbasi66/agriscan-backend)

The 3D scene is rendered with Three.js and WebGL. WebGPU availability is detected and shown as a capability badge; it is not the current renderer.

---

### AI Chat Application

**Real-time chat with accounts, conversation history and a mock AI reply service.**

A full-stack chat application with a vanilla JavaScript frontend and a FastAPI backend. Users can register, sign in, create chat sessions and exchange messages in real time over WebSockets. Messages and sessions are stored in MongoDB, and JWT authentication protects user data.

The AI response layer is currently a mock implementation, designed as a replaceable service rather than a production LLM integration.

- Account registration and login with JWT authentication
- Real-time messaging over WebSockets with reconnect handling
- Chat sessions and message history stored in MongoDB
- Mock AI reply service ready to be replaced with a hosted model

**Stack:** HTML, CSS, JavaScript, FastAPI, Python, WebSockets, MongoDB, JWT.

**Links:** [Live demo](https://chat-app-steel-alpha.vercel.app/) · [GitHub repository](https://github.com/Rabiabbasi66/Chat-app)

The live demo uses the mock AI response service included in the repository.

---

### 3D Portfolio Website

**This site: a hand-built portfolio with a warm editorial design and a small Three.js layer.**

A single-page portfolio written in plain HTML, CSS and JavaScript, with no frontend framework or build step. The visual system uses a warm white and beige palette with terracotta accents, self-hosted Inter, a typewriter hero, subtle Three.js shapes and a responsive project grid.

- Responsive layout at phone, tablet and desktop widths, with a mobile navigation menu
- Skills grid rendered from a single `SKILLS` array, keyboard-accessible project filters, visible focus states and reduced-motion support
- Contact form with client-side validation and a FastAPI and MongoDB service
- Email address assembled on click rather than exposed as a plain `mailto:` link in the HTML
- Three.js background paused when the hero is off-screen or the tab is hidden
- Includes a RAG chatbot that answers questions about me.

**Stack:** HTML, CSS, JavaScript, Three.js, FastAPI, Python, MongoDB, Vercel.

**Links:** [Live site](https://fazal-rabbi-abbasi-website.vercel.app/) · [GitHub repository](https://github.com/Rabiabbasi66/Fazal-Rabbi-Abbasi-Website)

---

## RAG chatbot

The live site has a floating **Ask about Fazal** chat widget. It sends questions to the FastAPI endpoint at `POST /api/chat`; the backend searches the portfolio knowledge base and streams an answer back to the browser.

How it works, in plain words:

1. **Chunking:** `ingest.py` reads the Markdown files in `knowledge/` by heading and breaks long sections into small pieces of about 400 tokens with a 50-token overlap, so each piece stays focused but keeps context.
2. **Embeddings:** every chunk is turned into a 768-number vector with Gemini `gemini-embedding-001` and saved in `backend/kb.json` along with its source file and heading.
3. **Top-5 retrieval:** the question is embedded the same way, compared with every stored chunk by cosine similarity, and the five closest chunks above the similarity threshold are selected.
4. **Grounded prompt:** those five chunks are sent to the Gemini chat model with instructions to answer only from the retrieved text and say when the answer is not in the knowledge base. This keeps answers tied to my real portfolio content instead of guessing.
5. **Streaming:** the backend sends Server-Sent Events (`token`, `sources`, `done`) as the answer is generated, so the widget shows words immediately and displays source chips for the chunks used.

### Updating the knowledge base

Edit or add files in `knowledge/`, then run `python ingest.py` from the repo root (see [Local development and tests](#local-development-and-tests)). This reads `GEMINI_API_KEY` from `backend/.env` (or the environment) and rebuilds `backend/kb.json`. Commit the changed knowledge files together with the rebuilt `backend/kb.json` and push to `main`; Vercel redeploys the backend with the new embeddings. Changing `knowledge/` alone does not update the live chatbot until `python ingest.py` is run. For an offline test run, use `python ingest.py --provider local`.

---

## Technical skills

The portfolio renders these from one `SKILLS` array in `main.js`, grouped by category.

### Skills (30)

- **Languages & Frontend:** Python, HTML, CSS, JavaScript, React, Three.js (basic)
- **Mobile:** Flutter, React Native
- **Backend & APIs:** FastAPI, REST APIs, Redis, Postman
- **Databases:** MongoDB, PostgreSQL
- **AI & ML:** LLMs, Prompt engineering, Token prediction (how LLMs generate text), Ultralytics YOLOv8 (classification), Streamlit, Modal
- **DevOps & Cloud:** Linux, Docker, Nginx, Git, GitHub, CI/CD, Jenkins, GitHub Actions
- **Deployment:** Vercel, Netlify

### AI knowledge

- **How LLMs work:** Tokens, next-token prediction, context windows, hallucination
- **Prompt engineering**
- **AI-assisted development:** I use AI tools to speed up code implementation; the idea, logic and architecture are mine.

I use AI tools to design, code, debug and review faster while I own the architecture and verify the result.

### Builds

- Production-level web apps
- Mobile: know Flutter and React Native, no shipped app yet

---

## Education

**BS Software Engineering**

Sarhad University of Science and Information Technology, Peshawar

2023 to 2027 · Currently 8th semester (final year)

Coursework and projects span full-stack web development, AI engineering, databases, Linux, containerisation and deployment. My final-year project is AgriScan 3D, an AI-assisted crop surveying platform using Ultralytics YOLOv8 image classification.

---

## How it fits together

```text
Browser (static site on Vercel)
  ├─ index.html + style.css + main.js      -> portfolio UI, contact form, GitHub feed
  ├─ chat.js                               -> floating "Ask about Fazal" widget (SSE)
  ├─ three-scene.js (desktop only)         -> decorative Three.js hero background
  └─ fetch / streaming POST
        │
        ├─ POST /contact ──> FastAPI (backend/, Vercel Python function)
        │                       ├─ validates input, rate limits (MongoDB TTL counters)
        │                       ├─ stores message in MongoDB `contacts`
        │                       └─ sends SMTP notification + auto-reply
        │
        └─ POST /api/chat ──> FastAPI
                                ├─ prompt-injection guard + per-IP/daily limits
                                ├─ Gemini `gemini-embedding-001` (question vector)
                                ├─ cosine top-5 search over backend/kb.json
                                ├─ grounded strict prompt + Gemini chat stream
                                └─ SSE tokens + sources back to chat.js
```

## Repository layout

```text
.
├── index.html          # Single-page portfolio
├── style.css           # Design tokens, layout and responsive styles
├── main.js             # Typing hero, skills rendering, navigation and form logic
├── chat.js             # RAG chat widget (calls POST /api/chat, renders SSE)
├── three-scene.js      # Subtle Three.js hero background (desktop, fine pointer)
├── knowledge/          # Markdown knowledge base for the RAG assistant
├── ingest.py           # Chunks knowledge/, embeds with Gemini, writes backend/kb.json
├── learn_rag.py        # Offline walkthrough of the RAG pipeline
├── robots.txt / sitemap.xml / vercel.json  # SEO and site security headers
├── images/             # Portrait, project and social preview images
├── fonts/              # Self-hosted Inter font files
├── docs/               # Deployment and RAG explanation notes
└── backend/            # FastAPI service: contact, projects, skills, services, auth, chat
    ├── app/            # Settings, routes, RAG modules, security and rate limiting
    ├── tests/          # pytest suite (offline, no API keys needed)
    ├── kb.json         # Built knowledge-base vectors (committed)
    ├── requirements.txt / requirements-dev.txt
    └── .env.example    # Placeholder-only list of backend environment variables
```

The frontend is intentionally static. The contact form posts to the FastAPI service in `backend/`, which stores submissions in MongoDB and sends an SMTP notification.

---

## Environment variables

Copy `backend/.env.example` to `backend/.env` for local work and fill in the values there. In production, set the same names in the **Vercel backend project** (`fazal-rabbi-abbasi-website-dcbx`) under Settings -> Environment Variables. Never commit `backend/.env`, and never expose these values in frontend files.

| Variable | Needed for | Where set |
|---|---|---|
| `MONGODB_URL` | MongoDB Atlas connection string (least-privilege database user) | `backend/.env`, Vercel backend |
| `DATABASE_NAME` | Database name (default `portfolio_db`) | `backend/.env`, Vercel backend |
| `SECRET_KEY` | JWT signing secret; required in production, at least 32 random characters | `backend/.env`, Vercel backend |
| `ALGORITHM` | JWT algorithm (default `HS256`) | optional, defaults in code |
| `ACCESS_TOKEN_EXPIRE_MINUTES` / `REFRESH_TOKEN_EXPIRE_DAYS` | Token lifetimes | optional, defaults in code |
| `ENVIRONMENT` | `production` in production; `development` adds localhost CORS origins | `backend/.env`, Vercel backend |
| `DEBUG` | Disables API docs when false (default) | optional |
| `CORS_ORIGINS` | Optional comma-separated override; leave empty to allow only the canonical site | optional |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | Contact notification and auto-reply email | `backend/.env`, Vercel backend |
| `ADMIN_EMAIL` | Recipient of contact notifications | `backend/.env`, Vercel backend |
| `GEMINI_API_KEY` | Gemini embeddings and chat answers | `backend/.env`, Vercel backend, local shell for `ingest.py` |
| `GEMINI_EMBEDDING_MODEL` | Embedding model (default `gemini-embedding-001`) | optional, defaults in code |
| `GEMINI_CHAT_MODEL` | Chat model (default `gemini-3.5-flash-lite`) | optional, defaults in code |
| `CHAT_TOP_K`, `CHAT_MAX_INPUT_CHARS`, `CHAT_DAILY_LIMIT`, `CHAT_TIMEOUT_SECONDS`, `CHAT_MAX_OUTPUT_TOKENS` | RAG chat retrieval and limits | optional, defaults in code |

Frontend files contain no API keys: `chat.js` and `main.js` only call the public backend URL.

---

## Local development and tests

Backend (Windows paths shown; use `python3`/`bin` on Linux/macOS):

```bash
cd backend
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements-dev.txt
venv\Scripts\python.exe -m pytest -q
venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Run the static frontend with any local server (for example `python -m http.server 5500` from the repo root), then open `http://localhost:5500/`. In development set `ENVIRONMENT=development` in `backend/.env` so localhost origins are allowed by CORS.

The pytest suite is offline: it uses a local test knowledge base and mocked LLM/embedding calls, so it needs no Gemini key and does not touch production MongoDB.

### Updating the knowledge base after editing `knowledge/`

From the repo root with backend dependencies installed and `GEMINI_API_KEY` available in the environment or `backend/.env`:

```bash
python ingest.py
```

The script prints the chunk count and `provider=gemini` without printing the key. Commit the changed `knowledge/*.md` files together with the rebuilt `backend/kb.json`; Vercel redeploys the backend on push to `main`.

---

## Contact

- **Email:** [rabif1820@gmail.com](mailto:rabif1820@gmail.com)
- **LinkedIn:** [fazal-e-rabbi-abbasi-a0200a443](https://www.linkedin.com/in/fazal-e-rabbi-abbasi-a0200a443/)
- **GitHub:** [Rabiabbasi66](https://github.com/Rabiabbasi66)
- **Portfolio:** [fazal-rabbi-abbasi-website.vercel.app](https://fazal-rabbi-abbasi-website.vercel.app/)
- **WhatsApp:** [Chat on WhatsApp](https://wa.me/923110853195)
- **Upwork:** [Freelance profile](https://www.upwork.com/freelancers/~014851cdad1612d7e5)
- **Instagram:** [@fazal_rabbi2816](https://www.instagram.com/fazal_rabbi2816/)
- **Location:** Abbottabad, Pakistan
- **Languages:** English, Urdu
- **Availability:** Internships and entry-level roles, on-site in Abbottabad or remote

---

## Operations

- **Uptime checks:** point a free monitor (UptimeRobot or Better Stack) at `https://fazal-rabbi-abbasi-website.vercel.app/` and `https://fazal-rabbi-abbasi-website-dcbx.vercel.app/health` (HTTP 200 expected; `/health` pings MongoDB with a 3-second timeout and returns 503 if the database is unreachable).
- **Chatbot error visibility:** Vercel backend logs show sanitized warnings (no question text, IPs or keys). MongoDB `chat_logs` stores non-personal metadata per chat outcome (`answered`, `unknown`, `refused`, `quota`, `error`, `question_length`, `top_source`, `top_score`, `created_at`).
- **Rate limits:** `rate_limits` and `chat_daily_counters` live in MongoDB with TTL indexes, so they survive serverless cold starts. The `expires_at` TTL index removes expired counters automatically.
- **Gemini cost/quota:** in Google AI Studio set a project budget alert (for example at 50%, 90% and 100%) and watch https://aistudio.google.com/rate-limit. Keep `CHAT_DAILY_LIMIT` modest.
- **MongoDB Atlas:** use a dedicated least-privilege user (read/write on `portfolio_db` only, not `atlasAdmin`), store the URI only in env vars, and restrict Network Access to required sources/Vercel.

Deployment details are in `docs/DEPLOYMENT.md`; design decisions are recorded in `DECISIONS.md`.

## Notes

This repository contains a personal portfolio and its supporting backend. The live site is deployed on Vercel; project demos and repositories are linked above. The Windows agent download and API health endpoint belong to DevOps Monitor Pro and are hosted separately.
