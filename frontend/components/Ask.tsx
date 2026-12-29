"use client";

import Link from "next/link";
import { useEffect, useEffectEvent, useRef, useState } from "react";

import { Aditi, type Mood } from "@/components/Aditi";
import { AnswerSheet } from "@/components/AnswerSheet";
import { Header } from "@/components/Header";
import { askQuestion, getHealth, readQuestion } from "@/lib/api";
import type { Answer } from "@/lib/types";
import { SUBJECTS } from "@/lib/levels";
import { useToken } from "@/lib/useToken";

const TYPED = [
  { name: "Quick sum", level: "4", question: "24 × 15" },
  { name: "Balance an equation", level: "8", question: "Balance: Fe + O2 -> Fe2O3" },
  { name: "Algebra", level: "10", question: "Solve x^2 - 5x + 6 = 0" },
  { name: "JEE calculus", level: "jee", question: "lim x->0 (1 - cos(x))/x^2" },
];
const IN_WORDS = [
  { name: "Story sum", level: "2", question: "Ravi has 12 mangoes. He gives 5 to his sister and buys 3 more. How many does he have now?" },
  { name: "Biology", level: "7", question: "Why do most leaves look green?" },
  { name: "Physics", level: "9", question: "A car starts from rest and speeds up at 2 m/s^2 for 5 seconds. How fast is it going, and how far has it gone?" },
];

const OPENINGS: Record<Answer["flag"], string> = {
  verified: "Got it. I checked it a second way too.",
  unverified: "Here is what I think. I could not check this one with a calculation.",
  needs_review: "I am not sure about this one. Please read the note.",
};

/** Drop, paste, pick or type a question and get an answer or hints. The class comes from the account. */
export function Ask() {
  const { token, email, level, ready } = useToken();
  const [text, setText] = useState("");
  const [subject, setSubject] = useState("");
  const [picture, setPicture] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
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

  async function ask(question: string, hints: boolean, forLevel = level ?? "auto", forSubject = subject) {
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
      setAnswer(await askQuestion(token, question, forLevel, forSubject));
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not answer this question.");
    } finally {
      setBusy(null);
    }
  }

  /** Read the picture and answer it at once. Stop only when the student has to fix something first. */
  async function takePicture(file: File | undefined) {
    if (!file || busy) return;
    setAnswer(null);
    if (!file.type.startsWith("image/")) return setMessage("I can only read pictures. Try a screenshot or a photo.");
    if (!token) return setMessage("Please sign in first, then I can read your picture.");
    setPicture(URL.createObjectURL(file));
    setText("");
    setBusy("photo");
    setMessage(null);
    try {
      const read = await readQuestion(token, file, subject);
      setText(read.text);
      if (!read.text) setMessage("I could not read any text. Try a sharper, closer picture.");
      else if (read.needs_diagram) setMessage("I could not make out the whole figure. Add what is missing in the box, then press Answer it.");
      else if (read.confidence < 0.6) setMessage("This was hard to read. Fix anything I got wrong, then press Answer it.");
      else await ask(read.text, false);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not read the picture.");
    } finally {
      setBusy(null);
    }
  }

  // The whole page takes a picture. Without this, a near miss makes the browser leave the page to show the file.
  const onTransfer = useEffectEvent((event: DragEvent | ClipboardEvent) => {
    const data = "clipboardData" in event ? event.clipboardData : event.dataTransfer;
    if (!data?.types.includes("Files")) return;
    // Copied text can carry a picture of itself. Let the box take the text.
    if (event.type === "paste" && data.types.includes("text/plain")) return;
    event.preventDefault();
    setDragging(event.type === "dragover");
    if (event.type !== "dragover") takePicture(data.files[0]);
  });

  useEffect(() => {
    const transfer = (event: DragEvent | ClipboardEvent) => onTransfer(event);
    const leave = (event: DragEvent) => {
      if (!event.relatedTarget) setDragging(false);
    };
    window.addEventListener("dragover", transfer);
    window.addEventListener("drop", transfer);
    window.addEventListener("paste", transfer);
    window.addEventListener("dragleave", leave);
    return () => {
      window.removeEventListener("dragover", transfer);
      window.removeEventListener("drop", transfer);
      window.removeEventListener("paste", transfer);
      window.removeEventListener("dragleave", leave);
    };
  }, []);

  useEffect(() => () => {
    if (picture) URL.revokeObjectURL(picture);
  }, [picture]);

  const covered = Boolean(answer && hintsFirst && !revealed && answer.hints.length);
  const mood: Mood = busy ? "thinking" : answer ? (answer.flag === "verified" ? "proud" : "thinking") : message ? "oops" : "happy";
  const says =
    busy === "photo"
      ? "Reading your picture…"
      : busy
        ? "Working it out and checking it. A long question can take a minute."
        : answer
          ? covered
            ? "Let us do it together. Here is a hint."
            : answer.checked_by === "web"
              ? "I looked it up, and a second check agreed."
              : OPENINGS[answer.flag]
          : (message ?? "Ask me anything from school. I am good at showing the steps.");

  return (
    <div className="field field-marigold overflow-x-clip">
      <Header email={email} />
      <section className="mx-auto w-full max-w-6xl px-4 pt-6 pb-44 lg:pt-10 lg:pb-72">
        <h1 className="rise text-[2.75rem] sm:text-6xl">Show me any question.</h1>
        <p className="rise mt-4 max-w-[42rem] text-lg" style={{ "--wait": "90ms" } as React.CSSProperties}>
          Drop a screenshot, paste a picture, or type it. Any subject, from KG to JEE and NEET. Aditi answers, checks
          it a second way, and explains it for your class.
        </p>

        <div className="mt-8 grid grid-cols-1 items-start gap-x-10 gap-y-10 lg:grid-cols-2">
          <form
            onSubmit={(event) => {
              event.preventDefault();
              ask(text, false);
            }}
          >
            <div
              className={`sheet relative overflow-hidden shadow-[0_6px_0_rgb(20_24_61/0.18)] ${dragging ? "outline-4 outline-offset-4 outline-ink outline-dashed" : ""}`}
            >
              {picture ? (
                // eslint-disable-next-line @next/next/no-img-element -- a local file, which next/image cannot improve
                <img src={picture} alt="Your question" className="max-h-64 w-full border-b border-rule object-contain p-3" />
              ) : null}
              <label htmlFor="question" className="sr-only">
                Your question
              </label>
              <textarea
                id="question"
                value={text}
                onChange={(event) => setText(event.target.value)}
                rows={picture ? 3 : 4}
                maxLength={3000}
                placeholder={dragging ? "Drop it here" : "Drop, paste or type your question"}
                className="notebook-input block w-full resize-y px-5 text-xl outline-none"
              />
              {busy ? <div aria-hidden="true" className="scan absolute inset-x-0 top-0 h-1 bg-red-pen" /> : null}
              <div className="flex flex-wrap items-center gap-3 border-t border-rule p-3">
                <label className={`key key-white key-small ${busy ? "opacity-55" : "cursor-pointer"}`}>
                  Choose a picture
                  <input
                    type="file"
                    accept="image/*"
                    disabled={busy !== null}
                    onChange={(event) => {
                      takePicture(event.target.files?.[0]);
                      event.target.value = "";
                    }}
                    className="sr-only"
                  />
                </label>
                <select
                  aria-label="Subject"
                  value={subject}
                  disabled={busy !== null}
                  onChange={(event) => setSubject(event.target.value)}
                  className="h-11 rounded-xl border border-rule px-3"
                >
                  <option value="">Any subject</option>
                  {SUBJECTS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="mt-5 flex flex-wrap items-end gap-4">
              <button type="submit" disabled={busy !== null} className="key text-lg">
                {busy === "photo" ? "Reading…" : busy ? "Working…" : "Answer it"}
              </button>
              <button type="button" disabled={busy !== null} onClick={() => ask(text, true)} className="key key-white text-lg">
                Give me hints
              </button>
            </div>
            {token && !level ? (
              <p className="mt-5">
                <Link href="/dashboard" className="font-semibold underline underline-offset-4">
                  Tell Aditi your class once
                </Link>
                , so that she explains at your level.
              </p>
            ) : null}

            <div role="group" aria-label="Example questions" className="mt-7 flex flex-wrap items-center gap-2.5">
              <span className="mr-1">Try one:</span>
              {[...TYPED, ...(ai ? IN_WORDS : [])].map((example) => (
                <button
                  key={example.name}
                  type="button"
                  disabled={busy !== null}
                  onClick={() => {
                    setPicture(null);
                    setSubject("");
                    setText(example.question);
                    ask(example.question, false, example.level, "");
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
            ) : ready && !token ? (
              <p className="mt-5 text-[0.95rem]">
                <Link href="/login" className="font-semibold underline underline-offset-4">
                  Sign in
                </Link>{" "}
                to use pictures and to keep your questions.
              </p>
            ) : null}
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
                    setPicture(null);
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
