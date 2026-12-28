"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { Header } from "@/components/Header";
import { MathText } from "@/components/MathText";
import { Notebook } from "@/components/Notebook";
import { answerPuzzle, getPuzzle } from "@/lib/api";
import type { Puzzle, TeachReply } from "@/lib/types";
import { useToken } from "@/lib/useToken";

const LEVELS = ["Foundation", "JEE Main", "JEE Advanced"];

type Stage = "line" | "reason" | "fix" | "done";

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

  return (
    <>
      <Header email={email} />
      <main className="mx-auto w-full max-w-6xl px-4 py-8">
        <h1 className="text-3xl font-semibold tracking-tight">Teach Aditi</h1>
        <p className="mt-2 max-w-prose text-muted">
          Aditi solved this one and is sure she is right. She is not. Find her mistake and teach her.
        </p>
        <fieldset className="mt-5 flex flex-wrap gap-x-5 gap-y-2">
          <legend className="sr-only">Level</legend>
          {LEVELS.map((name) => (
            <label key={name} className="flex cursor-pointer items-center gap-2">
              <input type="radio" name="level" checked={level === name} onChange={() => setLevel(name)} />
              {name}
            </label>
          ))}
        </fieldset>

        {error ? (
          <p role="alert" className="mt-5 rounded-md bg-page p-4">
            {error}{" "}
            <button type="button" onClick={() => load(level)} className="cursor-pointer text-pen underline underline-offset-4">
              Try again
            </button>
          </p>
        ) : null}

        {puzzle ? (
          <div className="mt-6 grid gap-8 lg:grid-cols-2">
            <div>
              <h2 className="mb-3 font-semibold">{puzzle.title}</h2>
              <Notebook
                lines={puzzle.lines.map((text, index) => ({
                  text,
                  status:
                    stage !== "line" && index + 1 === line ? "wrong" : index === 0 ? "start" : undefined,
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
            </div>

            <div aria-live="polite">
              <p className="rounded-md bg-page p-4 font-hand text-xl text-pen">
                <span className="font-bold">Aditi:</span>{" "}
                {stage === "done" ? (
                  "That makes sense now. Thank you for teaching me!"
                ) : (
                  <MathText>{reply?.message ?? puzzle.says}</MathText>
                )}
              </p>
              {stage !== "done" ? <p className="mt-5 text-lg font-medium">{ASK[stage]}</p> : null}

              {stage === "reason" ? (
                <ul className="mt-3 space-y-2">
                  {reasons?.map((reason) => (
                    <li key={reason.id}>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => answer({ line: line!, reason: reason.id })}
                        className="w-full cursor-pointer rounded-md bg-page px-4 py-3 text-left hover:text-pen hover:shadow-md"
                      >
                        {reason.text}
                      </button>
                    </li>
                  ))}
                </ul>
              ) : null}

              {stage === "fix" ? (
                <form
                  className="mt-3 flex flex-wrap gap-3"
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
                    className="min-w-0 flex-1 rounded-md px-4 py-2 font-hand text-xl text-pen shadow-sm"
                  />
                  <button
                    type="submit"
                    disabled={busy || !fix.trim()}
                    className="cursor-pointer rounded-md bg-pen px-5 py-2 font-medium text-white hover:bg-ink disabled:cursor-default disabled:opacity-60"
                  >
                    Show Aditi
                  </button>
                </form>
              ) : null}

              {stage === "done" ? (
                <div className="mt-5">
                  <p className="text-lg">
                    You taught her: <strong>{learned.at(-1)}</strong>
                    {tries === 0 ? ", first try at every step." : "."}
                  </p>
                  <button
                    type="button"
                    onClick={() => load(level)}
                    className="mt-4 cursor-pointer rounded-md bg-pen px-5 py-2.5 font-medium text-white hover:bg-ink"
                  >
                    Next problem
                  </button>
                </div>
              ) : null}

              {learned.length > 0 ? (
                <div className="mt-8 text-sm text-muted">
                  <h3 className="font-semibold text-ink">What Aditi has learned from you</h3>
                  <ul className="mt-1 list-inside list-disc">
                    {[...new Set(learned)].map((name) => (
                      <li key={name}>{name}</li>
                    ))}
                  </ul>
                </div>
              ) : null}
            </div>
          </div>
        ) : error ? null : (
          <p className="mt-6 text-muted">Aditi is writing…</p>
        )}
      </main>
    </>
  );
}
