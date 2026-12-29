# Document Assistant

A chatbot that answers questions from your PDF documents.

## Features

- Streaming chat with saved history
- PDF upload and document search (RAG)
- Accounts and login; each user sees only their own chats and documents
- Retries, logging and request limits
- Runs with Docker

## Architecture

```
Browser -> React (nginx) -> FastAPI -> PostgreSQL + pgvector
                               |
                               v
                            Gemini API
```

| Folder | Content |
|---|---|
| `backend/app/auth` | Registration, login, rate limits |
| `backend/app/chat` | Conversations and history |
| `backend/app/rag` | PDF reading, chunking, search |
| `backend/app/llm` | Gemini chat and embedding clients |
| `backend/app/db` | Database tables |
| `backend/migrations` | Database changes |
| `frontend/src` | Web interface |

## Requirements

- Git
- Docker Desktop (or Docker with Compose)
- A Gemini API key from Google AI Studio

For development also: [uv](https://docs.astral.sh/uv/) and Node.js 22.12 or newer.

## Quick start (Docker)

1. Get the code:

   ```powershell
   git clone https://github.com/AbdallahKandil/Chatpot.git
   cd Chatpot
   ```

2. Create your settings file:

   ```powershell
   copy .env.example .env
   ```

3. Fill in `.env`:

   ```
   GEMINI_API_KEY=your-key
   GEMINI_MODEL=gemini-3.1-flash-lite
   POSTGRES_PASSWORD=letters-and-numbers-only
   DATABASE_URL=postgresql+asyncpg://app:YOUR_PASSWORD@127.0.0.1:5433/chatbot
   JWT_SECRET=a-long-random-value
   ```

   Create the secret with:

   ```powershell
   docker run --rm python:3.13-slim python -c "import secrets; print(secrets.token_hex(32))"
   ```

4. Start the app:

   ```powershell
   docker compose up -d --build
   ```

5. Open http://localhost:8080, register and upload a PDF.

## Settings

| Name | Required | Default |
|---|---|---|
| `GEMINI_API_KEY` | Yes | |
| `GEMINI_MODEL` | Yes | |
| `POSTGRES_PASSWORD` | Yes | |
| `DATABASE_URL` | Yes (Docker replaces it) | |
| `JWT_SECRET` | Yes, 32+ characters | |
| `GEMINI_EMBEDDING_MODEL` | No | `gemini-embedding-2` |
| `COOKIE_SECURE` | No; `true` when using HTTPS | `false` |
| `LLM_TIMEOUT_SECONDS` | No | `60` |
| `LLM_MAX_ATTEMPTS` | No | `3` |
| `HISTORY_MAX_MESSAGES` | No (even number) | `20` |
| `LOG_LEVEL` | No | `INFO` |

## Development

Start the database (from the project folder):

```powershell
docker compose up -d db
```

Backend, in one terminal:

```powershell
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Frontend, in a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. API pages: http://127.0.0.1:8000/docs.

## Tests

Tests use a fake model and a separate database. Create it once:

```powershell
docker compose exec db createdb -U app chatbot_test
```

Then:

```powershell
cd backend
uv run python -m pytest
```

## Common commands

| Task | Command |
|---|---|
| Status | `docker compose ps` |
| Backend log | `docker compose logs backend --tail 40` |
| Stop | `docker compose down` |
| Update after code changes | `docker compose up -d --build` |

`docker compose down -v` also **deletes all data**.

## Troubleshooting

| Problem | Check |
|---|---|
| `Field required` | A required setting is missing from `.env` |
| Password authentication failed | The password changed after the database was first created |
| Rate limit reached | Wait, or check your Gemini plan limits |
| PDF has no text | Scanned PDFs need OCR first |

## Limitations

- Before public use: add HTTPS, `COOKIE_SECURE=true`, controlled registration and backups.
- No guest chat, admin role or embeddable chat button yet.
- On Gemini's free tier, Google may use the data you send.
