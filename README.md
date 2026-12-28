# Aditi

**Aditi finds the line where your maths went wrong.**

An answer key tells a student that they are wrong. It does not tell them where, or why.
Aditi checks every step of a student's working, marks the first line that breaks, and asks a question that helps them fix it.
She is built for students preparing for JEE, India's engineering entrance exam.

| Page | What it does | Needs an account |
|---|---|---|
| **Check my working** | Marks the first wrong step, asks a guiding question, shows proof, and offers a similar problem | No (yes for photos) |
| **Teach Aditi** | Aditi makes the mistake. The student finds it, explains it and writes the correct line | No |
| **Teacher view** | Shows the mistakes a class shares, and a five-minute starter for the next lesson | No for the sample class |
| **Solve a photo** | Reads a JEE question, solves it, checks the result a second way and explains it | Yes |

## How it decides

```mermaid
flowchart TD
    work["Student's lines, typed or read from a photo"] --> parse["Safe parser<br/>no eval, maths only"]
    parse --> compare{"Does this line say the same<br/>as the line before?"}
    compare -->|yes| next["Next line"]
    compare -->|cannot tell| unsure["Marked 'not checked'"]
    compare -->|no| proof["First wrong step,<br/>with a number that proves it"]
    proof --> rules["Repeat known mistakes on the line before.<br/>Which one gives the student's line?"]
    rules --> hint["A guiding question and a similar problem"]
    rules --> teacher["Teacher view"]
```

- **Maths decides, not an AI model.** Two lines are compared with algebra (SymPy) and with numbers. A "wrong" always comes from a value that fits one line and not the other.
- **Causes come from "buggy rules".** Aditi knows 37 common mistakes. She makes each one on purpose and sees which gives the student's line.
- **AI models only read photos, write solving plans for photo questions and word explanations.** Students confirm what was read before their working is checked.
- **"Calculation verified" has a limit.** It means that the result was confirmed by a second method. It cannot prove that the photo was read correctly.

## The look

The screens are built like a geometry box: marigold tin, cobalt ink, green board, white rulers and one red pen.

- **The marble run on the home page is the idea behind the checker.** A value of x rolls down the working, and the line that cannot hold it snaps.
- **Aditi is drawn in code** (`components/Aditi.tsx`). She watches the marble, and her face follows how the lesson is going.
- **There are four backgrounds** in `app/looks.css`. Change `data-look` in `app/layout.tsx` to `day`, `graph`, `paper` or `night`.
- **All motion is CSS and SVG**, with no animation library. It stops when a device asks for reduced motion.
- On phones, the main links sit at the bottom and maths signs have their own keys.

## How well it works

Run `python -m tests.accuracy` and `python -m tests.fuzz` in `backend/` to repeat these.

| Test | Result |
|---|---|
| Held-out worked solutions, first run before any tuning | right line in 33 of 34, right cause in 12 of 18 |
| The same set after fixes | right line in 34 of 34, right cause in 15 of 18 |
| Random correct solutions | 3,053 checked, none marked wrong |
| JEE-style problems written as solver plans | 30 of 30 solved and confirmed |

The limits of these numbers:

- We wrote the test solutions ourselves. They are not from real students yet.
- The JEE plans were written by hand, so they test the solver and not the AI model that reads questions.
- Photo reading has not been measured.

## Run it

You need Python 3.11+ and Node.js 20+. Checking, teaching and the sample class need **no keys at all**.

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000
```

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

### Turn on accounts, photos and classes

1. Create a project at [supabase.com](https://supabase.com) and run `supabase/schema.sql` in the SQL Editor. It is safe to run again after an update.
2. Create a **private** storage bucket named `question-images`, and turn on Email sign-in.
3. Get a key at [openrouter.ai/keys](https://openrouter.ai/keys).
4. Copy `backend/.env.example` to `backend/.env` and `frontend/.env.local.example` to `frontend/.env.local`, and fill them in.

| Backend variable | Purpose |
|---|---|
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` | Database, storage and sign-in checks |
| `OPENROUTER_API_KEY` | Photo reading, solving plans and explanations |
| `OPENROUTER_VISION_MODEL`, `OPENROUTER_TEXT_MODEL` | Models to use. Check that they are still offered on OpenRouter |
| `ADMIN_EMAILS` | Who can open `/admin`, separated by commas |
| `CORS_ORIGINS` | Address of the frontend |

| Frontend variable | Purpose |
|---|---|
| `NEXT_PUBLIC_API_URL` | Address of the backend |
| `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Accounts. Leave out for a demo without sign-in |

With Docker: copy `.env.example` to `.env` and to `backend/.env`, fill them in, then run `docker compose up --build`.

### Deploy

- **Backend** (Render, Fly.io or similar): deploy `backend/` with its Dockerfile and set `CORS_ORIGINS` to the frontend address.
- **Frontend** (Vercel): set the root to `frontend/` and set `NEXT_PUBLIC_API_URL` to the backend address.
- Do not create the demo admin account from `scripts/seed_demo_users.py` on a public site. Its password is in this repository.

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

## Project structure

```
backend/app/mathcore/   parser, step checker, misconceptions, puzzles, class summary, solver
backend/app/routes/     API
backend/app/services/   AI model calls, photo pipeline, time-limited maths processes
backend/tests/          tests, held-out solutions, accuracy and fuzz scripts
frontend/app/           pages: check, teach, teacher, dashboard, admin
supabase/schema.sql     database tables and access rules
```

## Student data

- Typed work checked without an account is not stored.
- A teacher sees only students who joined with the class code, under the name each student typed, and only work checked after joining.
