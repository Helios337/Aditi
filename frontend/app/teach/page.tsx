"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { Aditi, type Mood } from "@/components/Aditi";
import { Confetti } from "@/components/Confetti";
import { Header } from "@/components/Header";
import { MathText } from "@/components/MathText";
import { Notebook } from "@/components/Notebook";
import { answerPuzzle, getPuzzle } from "@/lib/api";
import type { Puzzle, TeachReply } from "@/lib/types";
import { useToken } from "@/lib/useToken";

const LEVELS = ["Foundation", "JEE Main", "JEE Advanced"];

type Stage = "line" | "reason" | "fix" | "done";

const STAGES: { id: Stage; label: string }[] = [
  { id: "line", label: "Find it" },
  { id: "reason", label: "Explain it" },
  { id: "fix", label: "Fix it" },
];

const ASK: Record<Stage, string> = {
  line: "Which line is the first wrong one? Choose it on the page.",
  reason: "What did she do wrong?",
  fix: "Write that line correctly for her.",
  done: "",
};

export default function TeachPage() {
  const { email } = useToken();
  const [level, setLevel] = useState(LEVELS[0]);
  const [puzzle, setPuzzle] = useState<Puzzle | null>(null);
  const [stage, setStage] = useState<Stage>("line");
  const [line, setLine] = useState<number | null>(null);
  const [reasons, setReasons] = useState<TeachReply["reasons"]>([]);
  const [fix, setFix] = useState("");
  const [reply, setReply] = useState<TeachReply | null>(null);
  const [tries, setTries] = useState(0);
  const [learned, setLearned] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const seen = useRef<string[]>([]);

  const load = useCallback(async (nextLevel: string) => {
    try {
      const next = await getPuzzle(nextLevel, seen.current);
      seen.current = [...seen.current, next.id.split("-")[0]].slice(-5);
      setPuzzle(next);
      setStage("line");
      setLine(null);
      setFix("");
      setReply(null);
      setTries(0);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load a puzzle.");
    }
  }, []);

  useEffect(() => {
    // Loading from the API on arrival and whenever the level changes.
    load(level);
  }, [level, load]);

  async function answer(fields: { line: number; reason?: string; fix?: string }) {
    if (!puzzle || busy) return;
    setBusy(true);
    setError(null);
    try {
      const result = await answerPuzzle({ id: puzzle.id, ...fields });
      setReply(result);
      if (!result.correct) {
        setTries((count) => count + 1);
      } else if (result.stage === "line") {
        setReasons(result.reasons);
        setStage("reason");
      } else if (result.stage === "reason") {
        setStage("fix");
      } else {
        setStage("done");
        if (result.learned) setLearned((list) => [...list, result.learned!]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not check that.");
    } finally {
      setBusy(false);
    }
  }

  const at = STAGES.findIndex((step) => step.id === stage);
  const mood: Mood =
    stage === "done" ? "proud" : busy ? "thinking" : reply && !reply.correct ? "sure" : stage === "line" ? "happy" : "oops";
  const stickers = [...new Set(learned)];

  return (
    <div className="field field-cobalt min-h-dvh overflow-x-clip pb-24">
      <Header email={email} />
      <main className="mx-auto w-full max-w-6xl px-4 py-6">
        <div className="flex flex-wrap items-end justify-between gap-x-10 gap-y-5">
          <div>
            <h1 className="text-4xl sm:text-5xl">Teach Aditi</h1>
            <p className="mt-2 max-w-[36rem] text-lg">
              She solved this one and is sure she is right. She is not. Find her mistake and teach her.
            </p>
          </div>
          <fieldset className="flex flex-wrap gap-2.5">
            <legend className="sr-only">Level</legend>
            {LEVELS.map((name) => (
              <label
                key={name}
                className="key key-white key-small"
              >
                <input type="radio" name="level" className="sr-only" checked={level === name} onChange={() => setLevel(name)} />
                {name}
              </label>
            ))}
          </fieldset>
        </div>

        {error ? (
          <p role="alert" className="sheet mt-6 flex flex-wrap items-center gap-4 p-4">
            {error}
            <button type="button" onClick={() => load(level)} className="key key-small">
              Try again
            </button>
          </p>
        ) : null}

        {puzzle ? (
          <div key={puzzle.id} className="relative mt-8">
            {stage === "done" ? <Confetti /> : null}
            <div className="flex items-end gap-5 sm:gap-7">
              <Aditi mood={mood} look={stage === "line" ? [3, 8] : [6, 3]} className="w-28 shrink-0 sm:w-56" />
              <div aria-live="polite" className="mb-6 min-w-0 flex-1 sm:mb-16">
                <p key={stage + tries + String(busy)} className="speech rise max-w-[34rem] text-lg sm:text-2xl">
                  {busy ? (
                    "Hmm, let me think…"
                  ) : stage === "done" ? (
                    "That makes sense now. Thank you for teaching me!"
                  ) : (
                    <MathText>{reply?.message ?? puzzle.says}</MathText>
                  )}
                </p>
              </div>
            </div>

            <div className="grid items-start gap-x-10 gap-y-8 lg:grid-cols-2">
              <div>
                <Notebook
                  key={stage === "line" ? "open" : "marked"}
                  marking={stage !== "line"}
                  lines={puzzle.lines.map((text, index) => ({
                    text,
                    status: stage !== "line" && index + 1 === line ? "wrong" : index === 0 ? "start" : undefined,
                  }))}
                  onPick={
                    stage === "line"
                      ? (picked) => {
                          setLine(picked);
                          answer({ line: picked });
                        }
                      : undefined
                  }
                  picked={line}
                />
                <p className="mt-4">Question type: {puzzle.title}</p>
              </div>

              <div className={stage === "line" ? "max-lg:order-first max-lg:pt-4" : ""}>
                <ol className="flex gap-3" aria-label="Your three jobs">
                  {STAGES.map((step, index) => {
                    const done = at === -1 || index < at;
                    return (
                      <li key={step.id} className="flex-1" aria-current={index === at ? "step" : undefined}>
                        <div className="h-3 overflow-hidden rounded-full bg-white/25">
                          {done ? <div className="grow h-3 rounded-full bg-marigold" /> : null}
                        </div>
                        <p className={`mt-1.5 ${index === at ? "font-semibold" : ""}`}>
                          {step.label}
                          {done ? <span aria-label="done"> ✓</span> : null}
                        </p>
                      </li>
                    );
                  })}
                </ol>

                {stage !== "done" ? <p className="mt-6 text-xl font-medium">{ASK[stage]}</p> : null}

                {stage === "reason" ? (
                  <ul className="mt-4 space-y-3.5">
                    {reasons?.map((reason, index) => (
                      <li key={reason.id} className="rise" style={{ "--wait": `${index * 70}ms` } as React.CSSProperties}>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => answer({ line: line!, reason: reason.id })}
                          className="key key-white w-full justify-start px-5 py-3 text-left font-medium"
                        >
                          {reason.text}
                        </button>
                      </li>
                    ))}
                  </ul>
                ) : null}

                {stage === "fix" ? (
                  <form
                    className="rise mt-4 flex flex-wrap gap-3"
                    onSubmit={(event) => {
                      event.preventDefault();
                      if (fix.trim()) answer({ line: line!, fix });
                    }}
                  >
                    <label htmlFor="fix" className="sr-only">
                      Correct line
                    </label>
                    <input
                      id="fix"
                      value={fix}
                      onChange={(event) => setFix(event.target.value)}
                      autoComplete="off"
                      autoCapitalize="off"
                      spellCheck={false}
                      className="min-w-0 flex-1 rounded-xl px-4 py-2 font-hand text-2xl text-pen focus-visible:outline-marigold"
                    />
                    <button type="submit" disabled={busy || !fix.trim()} className="key key-marigold">
                      Show Aditi
                    </button>
                  </form>
                ) : null}

                {stage === "done" ? (
                  <div className="rise mt-6">
                    <p className="text-xl">
                      You taught her: <strong>{learned.at(-1)}</strong>
                      {tries === 0 ? ", first try at every step." : "."}
                    </p>
                    <button type="button" onClick={() => load(level)} className="key key-marigold mt-5 text-lg">
                      Next problem
                    </button>
                  </div>
                ) : null}
              </div>
            </div>

            {stickers.length > 0 ? (
              <section className="mt-14">
                <h2 className="text-2xl">What she has learned from you</h2>
                <ul className="mt-4 flex flex-wrap gap-3">
                  {stickers.map((name) => (
                    <li key={name} className="pop rounded-full bg-marigold px-4 py-2 font-medium text-ink">
                      {name}
                    </li>
                  ))}
                </ul>
              </section>
            ) : null}
          </div>
        ) : error ? null : (
          <div className="mt-8 flex items-end gap-5">
            <Aditi mood="thinking" className="w-28 sm:w-56" />
            <p className="speech mb-12 text-xl">I am writing my answer…</p>
          </div>
        )}
      </main>
    </div>
  );
}
