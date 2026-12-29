# Aditi

**Paste any school question, from KG to JEE and NEET, in any subject. Aditi answers it, tells you what she checked, and helps you do the next one yourself.**

Any chatbot can answer a question. It sounds just as sure when it is wrong, and it does the thinking for you. Aditi is built around those two problems.

| | A chatbot | Aditi |
|---|---|---|
| **Is it right?** | You cannot tell | Every answer is marked: calculation checked, not checked, or do not rely on this |
| **Is it for my class?** | Only if you ask | You pick KG, Class 1 to 12, JEE or NEET once |
| **Do I learn it?** | It gives everything away | Hints first if you want them, then a similar question |
| **Where did I go wrong?** | It guesses | Algebra finds the first wrong line in your own maths steps |

## How it works

```mermaid
flowchart TD
    q["1. You paste a question<br/>and pick your class"] --> typed{"Typed maths or a<br/>chemical equation?"}
    typed -->|yes| solve["2. Solver works it out"]
    typed -->|"no, it is in words"| plan["AI writes the calculation as a plan"]
    plan -->|can be calculated| solve
    plan -->|"facts, reasons, essays"| ai["AI answers"]
    solve --> check["3. A second method checks the result<br/>(numbers, units or atoms)"]
    ai --> again["3. AI answers again,<br/>without seeing the first answer"]
    check --> lesson["4. Answer, hints and steps for your class,<br/>marked checked or not checked"]
    again --> lesson
    lesson --> you["5. Now you try: Aditi reads your steps<br/>and finds the first wrong line"]
```

| Kind of question | What stands behind the answer |
|---|---|
| Maths | SymPy solves it and a different, numeric method must agree |
| Anything in words, KG to Class 10 | One AI answers from a web search. A second AI checks the question and the answer against those pages, and the pages are listed |
| Physics, numerical chemistry (Class 11 and above) | Worked out with units. A formula whose units do not fit is refused and planned again |
| Chemical equations | Balanced with algebra, then every atom is counted |
| Biology, English, history, reasons (Class 11 and above) | Nothing can calculate these. Aditi says so, a second AI checks the answer, and she warns when they disagree |

"Calculation checked" has a limit. It means that the calculation is right. It cannot prove that the question was understood correctly, so the note under each answer says exactly what was calculated.

### The class decides the route

Students choose their class once, when they sign up. They can change it in **My questions**. Without an account, the AI works out the class from the question.

- **KG to Class 10:** web search, then a second AI as the checker.
- **Class 11, 12, JEE, NEET, or no class chosen:** AI writes the calculation, the solver works it out, and AI checks what cannot be calculated.
- **Typed maths and chemical equations** always go to the solver, in every class. It is exact and free.

"Checked with web pages" is weaker than "Calculation checked". Two AI models and a web page can all be wrong.

## The pages

| Page | What it is for | Needs an account |
|---|---|---|
| **Ask** (home) | Drop, paste or type a question, get an answer or hints | No (yes for photos) |
| **Check my working** | Marks the first wrong step in your maths and asks a guiding question | No (yes for photos) |
| **Teach Aditi** | Aditi makes the mistake. You find it, explain it and fix it | No |
| **My questions** | What you asked before, and joining a class | Yes |
| **Teacher view** | The mistakes a class shares, and a starter for the next lesson | No for the sample class |

### How "Check my working" decides

- **Maths decides, not an AI model.** Two lines are compared with algebra and with numbers. A "wrong" always comes from a value that fits one line and not the other.
- **Causes come from "buggy rules".** Aditi knows 37 common mistakes. She makes each one on purpose and sees which gives the student's line.

## The look

The screens are built like a geometry box: marigold tin, cobalt ink, green board, white rulers and one red pen.

- **The marble run is the idea behind the checker.** A value of x rolls down the working, and the line that cannot hold it snaps.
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
- **Answers to questions in words have not been measured.** They depend on the AI model you choose. Try 20 to 30 questions with known answers before you rely on one.
- Photo reading has not been measured.

## Run it

You need Python 3.11+ and Node.js 20+. Typed maths, balancing equations, checking, teaching and the sample class need **no keys at all**. Questions in words need an AI key.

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

### Turn on questions in words

1. Get a key at [openrouter.ai/keys](https://openrouter.ai/keys).
2. Copy `backend/.env.example` to `backend/.env`, set `OPENROUTER_API_KEY`, and restart the backend.

A question in words uses two to four AI calls. The default `openrouter/free` picks any free model that is up, so its quality varies and OpenRouter limits it each day. For better answers, set `OPENROUTER_TEXT_MODEL` to one strong model, and `OPENROUTER_VERIFY_MODEL` to a different one.

**Web search is not free, even with free models.** A search costs $0.001. With the two cheap models below, a question up to Class 10 cost about $0.002 in December 2026, and other questions about $0.0004.
We tested 22 questions with known answers, and `deepseek/deepseek-v4.1-flash-1214` for answers and photos with `qwen/qwen4-35b-a3b` as the checker got all of them right.
Set the daily limits below to match your credit.

### Turn on accounts, photos and classes

1. Create a project at [supabase.com](https://supabase.com) and run `supabase/schema.sql` in the SQL Editor. **Run it again after this update**: it adds two columns that keep answers.
2. Turn on Email sign-in.
3. Add the Supabase values to `backend/.env`, and copy `frontend/.env.local.example` to `frontend/.env.local` and fill it in.

| Backend variable | Purpose |
|---|---|
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` | Database, storage and sign-in checks |
| `OPENROUTER_API_KEY` | Questions in words, hints and steps, photo reading |
| `OPENROUTER_VISION_MODEL`, `OPENROUTER_TEXT_MODEL`, `OPENROUTER_VERIFY_MODEL` | Models that read photos, answer, and check. Check that they are still offered on OpenRouter |
| `GUEST_QUESTIONS_PER_DAY`, `ALL_GUESTS_QUESTIONS_PER_DAY`, `USER_QUESTIONS_PER_DAY` | Daily limits that protect your AI key. Counts are kept in memory, so a restart clears them |
| `ADMIN_EMAILS` | Who can open `/admin`, separated by commas |
| `CORS_ORIGINS` | Address of the frontend |

| Frontend variable | Purpose |
|---|---|
| `NEXT_PUBLIC_API_URL` | Address of the backend |
| `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Accounts. Leave out for a demo without sign-in |

With Docker: copy `.env.example` to `.env`, fill it in, then run `docker compose up --build`.

### Deploy on Vercel

`vercel.json` runs the site and the backend in one Vercel project, at one address.
The site is a Next.js service, and the backend runs from `backend/Dockerfile`.
Both of these Vercel features, Services and the Container Runtime, were in beta in December 2026.

1. Import the GitHub repository at [vercel.com/new](https://vercel.com/new). Keep the root directory as the top folder.
2. Add these environment variables: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `OPENROUTER_API_KEY`, the three `OPENROUTER_*_MODEL` names and `ADMIN_EMAILS`.
   Leave out `NEXT_PUBLIC_API_URL`, `CORS_ORIGINS` and `PORT`.
3. Deploy, then open `/health` on the new address. It should show `"ai":true`.
4. In Supabase, open **Authentication > URL Configuration**. Set the Site URL to the new address, and add `https://your-address/**` to the redirect URLs.
5. Give the OpenRouter key a credit limit that resets daily. The app counts its daily limits in memory, and Vercel clears that memory whenever the backend is idle.

The two halves can also run apart.
Deploy `backend/` with its Dockerfile on Render, Fly.io or similar, set `CORS_ORIGINS` there to the address of the site, and set `NEXT_PUBLIC_API_URL` on the site to the address of the backend.

### Demo accounts (optional)

This makes one student and one admin account and prints their passwords once:

```bash
SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=... python scripts/seed_demo_users.py
```

Set `DEMO_STUDENT_PASSWORD` and `DEMO_ADMIN_PASSWORD` to choose the passwords yourself.
Add `admin@aditi.dev` to `ADMIN_EMAILS` to let the admin account open `/admin`.

### Review answers

`/admin` lists the answers that nothing has checked yet.
Open one to correct it, approve it or hold it back.
The student then sees "Checked by a person", or no answer when it was held back.

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

```bash
cd frontend
npm run lint
npm run build
```

GitHub runs all of these on every pull request.

## Project structure

```
backend/app/services/ask.py    the whole answer flow: solve, check, teach, compare
backend/app/mathcore/          quick (typed questions), plan (solver), units, chemistry, answers (comparing),
                               parser, checker, misconceptions, teach, classroom
backend/app/services/          AI model calls, daily limits, time-limited maths processes
backend/app/routes/            API
backend/tests/                 tests, held-out solutions, accuracy and fuzz scripts
frontend/app/                  pages: ask (home), check, teach, teacher, dashboard, question, admin
supabase/schema.sql            database tables and access rules
```

## Student data

- Questions and working sent without an account are not stored by Aditi.
- Questions in words, and photos, are sent to the AI model through OpenRouter. Photos are not stored.
- Up to Class 10, a search based on the question is also sent to the search company Parallel, through OpenRouter.
- The class chosen at sign-up is kept with the account in Supabase.
- A teacher sees only students who joined with the class code, under the name each student typed, and only work checked after joining.

## Licence

[MIT](LICENSE)
