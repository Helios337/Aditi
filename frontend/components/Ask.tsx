"use client";

import { useEffect, useRef, useState } from "react";

import { Aditi, type Mood } from "@/components/Aditi";
import { AnswerSheet } from "@/components/AnswerSheet";
import { Header } from "@/components/Header";
import { askQuestion, getHealth, readQuestion } from "@/lib/api";
import type { Answer } from "@/lib/types";
import { LEVELS, useLevel } from "@/lib/useLevel";
import { useToken } from "@/lib/useToken";

const TYPED = [
  { name: "Class 4 sum", level: "4", question: "24 × 15" },
  { name: "Class 8 chemistry", level: "8", question: "Balance: Fe + O2 -> Fe2O3" },
  { name: "Class 10 algebra", level: "10", question: "Solve x^2 - 5x + 6 = 0" },
  { name: "JEE calculus", level: "jee", question: "lim x->0 (1 - cos(x))/x^2" },
];
const IN_WORDS = [
  { name: "Class 2 story", level: "2", question: "Ravi has 12 mangoes. He gives 5 to his sister and buys 3 more. How many does he have now?" },
  { name: "Class 7 biology", level: "7", question: "Why do most leaves look green?" },
  { name: "Class 9 physics", level: "9", question: "A car starts from rest and speeds up at 2 m/s^2 for 5 seconds. How fast is it going, and how far has it gone?" },
];

const OPENINGS: Record<Answer["flag"], string> = {
  verified: "Got it. I checked it a second way too.",
  unverified: "Here is what I think. I could not check this one with a calculation.",
  needs_review: "I am not sure about this one. Please read the note.",
};

/** Paste a question, choose a class, get an answer or hints. */
export function Ask() {
  const { token, email } = useToken();
  const [level, setLevel] = useLevel();
  const [text, setText] = useState("");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [hintsFirst, setHintsFirst] = useState(false);
  const [revealed, setRevealed] = useState(false);
  const [busy, setBusy] = useState<"ask" | "photo" | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [asked, setAsked] = useState(0);
  const [ai, setAi] = useState<boolean | null>(null);
  const result = useRef<HTMLElement>(null);

  useEffect(() => {
    getHealth()
      .then((health) => setAi(health.ai))
      .catch(() => setAi(null)); // asking will show the real error
  }, []);

  // On a phone the answer is below the question, so bring it up.
  useEffect(() => {
    if (asked && window.innerWidth < 1024) result.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [asked]);

  async function ask(question: string, hints: boolean, forLevel = level) {
    if (question.trim().length < 2) {
      setMessage("Type or paste a question first.");
      return;
    }
    setBusy("ask");
    setMessage(null);
    setAnswer(null);
    setHintsFirst(hints);
    setRevealed(false);
    setAsked((count) => count + 1);
    try {
      setAnswer(await askQuestion(token, question, forLevel));
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not answer this question.");
    } finally {
      setBusy(null);
    }
  }

  async function readPhoto(file: File | undefined) {
    if (!file || !token) return;
    setBusy("photo");
    setMessage(null);
    setAnswer(null);
    try {
      const read = await readQuestion(token, file);
      setText(read.text);
      setMessage(
        !read.text
          ? "I could not read any text. Try a sharper, closer photo."
          : read.needs_diagram
            ? "This question needs its figure, and I can only use the words. Describe the figure in the box before you ask."
            : "Compare this with your photo and fix anything I misread. Then ask."
      );
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not read the photo.");
    } finally {
      setBusy(null);
    }
  }

  const covered = Boolean(answer && hintsFirst && !revealed && answer.hints.length);
  const mood: Mood = busy ? "thinking" : answer ? (answer.flag === "verified" ? "proud" : "thinking") : message ? "oops" : "happy";
  const says =
    busy === "photo"
      ? "Reading your photo…"
      : busy
        ? "Working it out and checking it. A long question can take a minute."
        : answer
          ? covered
            ? "Let us do it together. Here is a hint."
            : OPENINGS[answer.flag]
          : (message ?? "Ask me anything from school. I am good at showing the steps.");

  return (
    <div className="field field-marigold overflow-x-clip">
      <Header email={email} />
      <section className="mx-auto w-full max-w-6xl px-4 pt-6 pb-44 lg:pt-10 lg:pb-72">
        <h1 className="rise text-[2.75rem] sm:text-6xl">Paste any question.</h1>
        <p className="rise mt-4 max-w-[42rem] text-lg" style={{ "--wait": "90ms" } as React.CSSProperties}>
          Any subject, from KG to JEE and NEET. Aditi answers it, checks the calculation a second way, and explains it
          for your class.
        </p>

        <div className="mt-8 grid items-start gap-x-10 gap-y-10 lg:grid-cols-2">
          <form
            onSubmit={(event) => {
              event.preventDefault();
              ask(text, false);
            }}
          >
            <div className="sheet relative overflow-hidden shadow-[0_6px_0_rgb(20_24_61/0.18)]">
              <label htmlFor="question" className="sr-only">
                Your question
              </label>
              <textarea
                id="question"
                value={text}
                onChange={(event) => setText(event.target.value)}
                rows={5}
                maxLength={3000}
                placeholder="Paste or type your question here"
                className="notebook-input block w-full resize-y px-5 text-xl outline-none"
              />
              {busy ? <div aria-hidden="true" className="scan absolute inset-x-0 top-0 h-1 bg-red-pen" /> : null}
            </div>
            <div className="mt-5 flex flex-wrap items-end gap-4">
              <div>
                <label htmlFor="level" className="block text-[0.95rem]">
                  Your class
                </label>
                <select id="level" value={level} onChange={(event) => setLevel(event.target.value)} className="mt-1 h-11 rounded-xl px-3">
                  {LEVELS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </div>
              <button type="submit" disabled={busy !== null} className="key text-lg">
                {busy === "ask" ? "Working…" : "Answer it"}
              </button>
              <button type="button" disabled={busy !== null} onClick={() => ask(text, true)} className="key key-white text-lg">
                Give me hints
              </button>
            </div>

            <div role="group" aria-label="Example questions" className="mt-7 flex flex-wrap items-center gap-2.5">
              <span className="mr-1">Try one:</span>
              {[...TYPED, ...(ai ? IN_WORDS : [])].map((example) => (
                <button
                  key={example.name}
                  type="button"
                  disabled={busy !== null}
                  onClick={() => {
                    setText(example.question);
                    ask(example.question, false, example.level);
                  }}
                  className="key key-white key-small"
                >
                  {example.name}
                </button>
              ))}
            </div>
            {ai === false ? (
              <p className="mt-5 max-w-[34rem]">
                No AI model is connected to this copy yet, so it answers typed maths and balances chemical equations.
                Questions in words need one.
              </p>
            ) : token ? (
              <label className="mt-5 block text-[0.95rem]">
                <span>Or take a photo of the question:</span>
                <input
                  type="file"
                  accept="image/*"
                  disabled={busy !== null}
                  onChange={(event) => {
                    readPhoto(event.target.files?.[0]);
                    event.target.value = "";
                  }}
                  className="mt-1 block w-full bg-transparent"
                />
              </label>
            ) : (
              <p className="mt-5 text-[0.95rem]">Sign in to use a photo and to keep your questions.</p>
            )}
          </form>

          <section ref={result} aria-live="polite" className="relative scroll-mt-4">
            <div className="flex items-end gap-5">
              <Aditi mood={mood} look={busy || !answer ? [-8, 1] : [1, 8]} className="w-28 shrink-0 sm:w-40" />
              <h2 key={says} className="rise speech mb-6 min-w-0 flex-1 text-xl sm:text-2xl">
                {says}
              </h2>
            </div>
            {answer ? (
              <div className="rise -mt-1">
                <AnswerSheet
                  key={asked}
                  answer={answer}
                  onReveal={() => setRevealed(true)}
                  hintsFirst={hintsFirst}
                  onPractice={(question) => {
                    setText(question);
                    ask(question, true);
                  }}
                />
              </div>
            ) : null}
          </section>
        </div>
      </section>
    </div>
  );
}
