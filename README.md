# ADITI

**ADITI** is a lean JEE doubt-solving pilot: upload a question image, extract text with an OpenRouter vision model, solve with SymPy, explain with an OpenRouter LLM, and manually review flagged answers.

Phase 0 scope: **Upload → Vision OCR → SymPy → LLM explanation → human review**.

## How it works

```mermaid
flowchart TD
    photo["Student uploads a question photo"] --> ocr["Vision model<br/>reads the text and models the problem"]
    ocr --> solver{"Can SymPy<br/>solve and check it?"}
    solver -->|yes| verified["verified<br/>answer is shown"]
    solver -->|the model answers alone| unverified["unverified<br/>shown with a warning"]
    solver -->|unsure or no match| review["needs_review<br/>answer is held back"]
    review --> admin["Admin review page"]
    verified --> explain["Text model writes the explanation"]
    unverified --> explain
    review --> explain
```

The student sees the status change while the question is processed.
SymPy decides whether an answer is verified, not the language model.

## Project structure

```
aditi/
├── backend/          FastAPI pipeline + API
├── frontend/         Next.js app (Vercel)
├── supabase/         Postgres schema
├── docker-compose.yml
└── .env.example      Docker + shared env template
```

## Prerequisites

- Node.js 20+ and Python 3.11+ (local dev), **or Docker**
- Supabase project (free tier)
- OpenRouter API key (get one at https://openrouter.ai/keys; free vision + text models configured in `.env`)

## Quick start with Docker (recommended)

Supabase stays hosted — Docker runs the backend and frontend only.

```bash
cd Aditi
cp .env.example .env
# Edit .env with your Supabase + OpenRouter keys

docker compose up --build
```

Open [http://localhost:3000](http://localhost:3000). Backend API: [http://localhost:8000/health](http://localhost:8000/health).

| Service | Port |
|---------|------|
| Frontend | 3000 |
| Backend | 8000 |

Stop: `docker compose down`

**Notes:**
- Root `.env` feeds both containers via `docker-compose.yml`.
- `NEXT_PUBLIC_*` vars are baked into the frontend image at build time. After changing them, rebuild: `docker compose up --build`.
- For local dev without Docker, copy the same values into `backend/.env` and `frontend/.env.local`.

## 1. Supabase setup

1. Create a project at [supabase.com](https://supabase.com).
2. Run `supabase/schema.sql` in the SQL Editor.
3. Create a **private** storage bucket named `question-images`.
4. Enable Email auth in Authentication → Providers.
5. Copy these values:
   - Project URL
   - Anon key
   - Service role key
   - JWT secret (Project Settings → API → JWT Secret)

## 2. Backend setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your keys
uvicorn app.main:app --reload --port 8000
```

Required env vars (see `.env.example`):

| Variable | Purpose |
|----------|---------|
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Server-side DB/storage access |
| `SUPABASE_JWT_SECRET` | Validate frontend auth tokens |
| `OPENROUTER_API_KEY` | OpenRouter API key for LLM calls |
| `OPENROUTER_VISION_MODEL` | Vision model used to OCR question images (e.g. `qwen/qwen2.5-vl-72b-instruct:free`) |
| `OPENROUTER_TEXT_MODEL` | Text model for problem modeling + explanations (e.g. `deepseek/deepseek-r1:free`) |
| `ADMIN_EMAILS` | Comma-separated admin emails for `/admin` |
| `CORS_ORIGINS` | e.g. `http://localhost:3000` |

API endpoints:

- `GET /health` — health check
- `POST /api/questions` — upload image (auth required)
- `GET /api/questions/{id}` — poll question status
- `GET /api/admin/questions` — review queue (admin only)
- `PATCH /api/admin/questions/{id}/review` - approve, correct or hold back an answer (admin only)

## 3. Frontend setup

```bash
cd frontend
npm install
cp .env.local.example .env.local
# Edit .env.local
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

Frontend env:

| Variable | Purpose |
|----------|---------|
| `NEXT_PUBLIC_SUPABASE_URL` | Supabase URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Supabase anon key |
| `NEXT_PUBLIC_API_URL` | Backend URL (default `http://localhost:8000`) |

## 4. Confidence flags

| Flag | Meaning |
|------|---------|
| `verified` | SymPy solved and verified — safe to show |
| `unverified` | LLM-only answer — shown with warning |
| `needs_review` | Low OCR confidence or solver disagreement — no bare final answer |

You are the review queue at pilot scale.
`/admin` lists the questions that nobody has checked yet.
Open one to see the photo, then write or correct the answer and approve it, or hold it back.
The student sees an approved answer as `verified`, with the note "Checked by a person".

![The review form below a question](docs/review.png)

## 5. Deploy (when ready)

- **Frontend:** Vercel — set root to `frontend/`, add env vars
- **Backend:** Render or Fly.io — deploy `backend/`, set env vars
- **Database:** Supabase (already hosted)

Update `CORS_ORIGINS` and `NEXT_PUBLIC_API_URL` to production URLs.

### Demo accounts (optional)

This makes one student and one admin account and prints their passwords once:

```bash
SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=... python scripts/seed_demo_users.py
```

Set `DEMO_STUDENT_PASSWORD` and `DEMO_ADMIN_PASSWORD` to choose the passwords yourself.
Add `admin@aditi.dev` to `ADMIN_EMAILS` to let the admin account open `/admin`.

## Test it

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest
```

The tests cover the SymPy solver, which answers may be shown as verified, the question pipeline who may open the API and what an admin review changes.
They need no keys and no network.

```bash
cd frontend
npm install
npm run lint
npm run build
```

GitHub runs all of these on every push.

To check the whole path by hand:

1. Open http://localhost:8000/health. It should answer.
2. Sign up, sign in and upload a photo of an algebra or calculus question.
3. Watch the status go from `processing` to `completed`.
4. An answer that SymPy could check is marked `verified`.
5. Upload a blurry photo. It should be marked `needs_review` and appear in `/admin`.

## Roadmap

| Phase | Scope |
|-------|-------|
| **0 (current)** | Vision OCR (OpenRouter) → SymPy → LLM explanation → manual review |
| 1 | PYQ retrieval corpus + Wolfram escalation |
| 2 | Vision LLM figures, Physics modeling, feedback |
| 3 | Full-scale architecture if pilot succeeds |

## Local development flow

1. Start backend on port 8000
2. Start frontend on port 3000
3. Sign up / sign in
4. Upload a JEE algebra/calculus question image
5. Watch status update on the question page
6. Review flagged items in `/admin`

## Licence

[MIT](LICENSE)
