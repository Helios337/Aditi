# Devpost draft: Aditi

Replace anything in [brackets] before you submit. Add your own experience where marked: judges can tell.

**Tagline:** Ask any school question, from KG to JEE. See what was checked, then do the next one yourself.

## The problem

A student solves a JEE problem, checks the answer key and sees that they are wrong. The key does not say where. So they read a perfect solution, nod, and make the same mistake next week.

The mistake is usually one line. Often it is not carelessness but a wrong idea that feels right: cancelling an x that could be zero, or squaring each part of a bracket. Answer apps hide that idea, because they replace the student's thinking with their own.

A teacher could spot it. But a teacher with a large class cannot read every line of every notebook.

[Add two or three sentences: when did this happen to you or a friend?]

## What Aditi does

- **Ask.** Paste a question from any subject and pick your class. Aditi answers it, explains it at your level, and marks the answer as checked or not checked. You can ask for hints instead of the answer.
- **Check my working.** Type your steps or photograph them. Aditi marks the first line that breaks and asks a question. She does not give the answer. If you want proof, she shows a number that fits one line and not the next. Then you get a similar problem.
- **Teach Aditi.** The roles swap. Aditi makes a common mistake and is sure she is right. You find the line, say what she got wrong and write the correct one.
- **Teacher view.** A teacher sees which mistakes the class shares and gets a five-minute starter for the next lesson.

## What is different

**She tells you how sure she is.** Maths is solved by algebra software and confirmed by a second method. Physics formulas must have the right units. Chemical equations have their atoms counted. Facts cannot be calculated, so Aditi says so, and warns you when two separate attempts disagree.

**Maths judges the work, not a chatbot.** A language model can praise a wrong step or "correct" a right one. Aditi compares each line with the one before it using algebra and numbers. When she cannot check a line, she says so.

**She finds the idea behind the mistake.** Aditi knows 37 common mistakes. She makes each one on purpose, starting from your last correct line, and sees which one gives what you wrote. This follows Brown and Burton's research on "buggy" rules in arithmetic, extended to algebra and calculus.

**She credits what you did right.** If the rest of your method is sound after the slip, she says so.

## How we built it

FastAPI and SymPy on the backend, Next.js on the frontend, Supabase for accounts and classes. We wrote our own maths parser, because the usual one runs its input as code. Heavy calculations run in separate processes with a time limit. AI models, through OpenRouter, read photos, plan the calculation for questions in words, answer questions that cannot be calculated, and write hints and steps.

## How we tested it

| Test | Result |
|---|---|
| 34 held-out solutions, first run before tuning | right line in 33, right cause in 12 of 18 |
| Same set after fixes | right line in 34, right cause in 15 of 18 |
| Random correct solutions | 3,053 checked, none marked wrong |
| JEE-style problems written as solver plans | 30 of 30 |

We wrote these tests ourselves, so they show that the engine works and not that students learn more. We have not measured photo reading, or answers to questions in words.

The most useful test was using the app itself. An automated run through the app showed that Aditi marked a correct integral of |x − 1| as wrong. Telling a student that correct work is wrong is the worst thing this tool could do. So we fixed it, then generated thousands of correct solutions to look for more.

## What is next

1. **Try it with students.** [N] students solve ten problems. Half see the answer key, half use Aditi. One week later, both groups get similar problems. We compare how often the same mistake returns.
2. Measure photo reading on real handwritten pages.
3. Cover coordinate geometry, vectors and probability.

## Use of AI

Claude Code wrote much of this version's code and tests, and the first draft of this text. [Say what you did yourself: the idea, decisions, testing, edits.] The app uses AI models to read photos, answer questions in words and write explanations. It does not use them to judge a student's steps.

## Built with

Python, FastAPI, SymPy, Next.js, TypeScript, Tailwind CSS, Supabase, OpenRouter

## One-minute demo video

1. (10 s) Paste a physics question. Show the "Calculation checked" mark and what was checked.
2. (20 s) Check my working: click **Integral**, check it, read the question aloud, then open the proof.
3. (20 s) Teach Aditi on JEE Main: pick the line, the reason and the fix.
4. (10 s) Teacher view: the shared mistake and the starter for the next lesson.
