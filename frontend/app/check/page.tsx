"use client";

import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState } from "react";

import { Aditi, type Mood } from "@/components/Aditi";
import { Confetti } from "@/components/Confetti";
import { Header } from "@/components/Header";
import { MathText } from "@/components/MathText";
import { Notebook } from "@/components/Notebook";
import { checkWorking, readWorking } from "@/lib/api";
import type { CheckReport } from "@/lib/types";
import { useToken } from "@/lib/useToken";

const EXAMPLES = [
  { name: "Quadratic", task: "auto", lines: ["(x + 3)^2 = 25", "x^2 + 9 = 25", "x^2 = 16", "x = ±4"] },
  { name: "Inequality", task: "auto", lines: ["(x + 1)/(x - 2) > 2", "x + 1 > 2(x - 2)", "x < 5"] },
  { name: "Derivative", task: "auto", lines: ["y = x^2 sin(x)", "dy/dx = 2x cos(x)"] },
  { name: "Integral", task: "auto", lines: ["∫_0^2 |x - 1| dx", "∫_0^2 (x - 1) dx", "[x^2/2 - x]_0^2", "0"] },
  { name: "Correct work", task: "auto", lines: ["sqrt(x + 2) = x", "x + 2 = x^2", "x = 2 or x = -1", "x = 2"] },
];

const TASKS = [
  { value: "auto", label: "Work it out for me" },
  { value: "solve", label: "Solve an equation or inequality" },
  { value: "simplify", label: "Simplify or evaluate" },
  { value: "differentiate", label: "Differentiate line 1" },
  { value: "integrate", label: "Integrate line 1" },
];

/** Signs that are slow to find on a phone keyboard. */
const KEYS = [
  { label: "x²", insert: "^2" },
  { label: "xⁿ", insert: "^" },
  { label: "√", insert: "sqrt(" },
  { label: "∫", insert: "∫ " },
  { label: "( )", insert: "()" },
  { label: "/", insert: "/" },
  { label: "±", insert: "±" },
  { label: "≤", insert: "≤" },
  { label: "≥", insert: "≥" },
  { label: "π", insert: "π" },
];

function headline(report: CheckReport): string {
  if (report.verdict === "wrong") return `Line ${report.first_wrong} does not follow.`;
  if (report.verdict === "unclear") return "No mistake found, but some lines were not checked.";
  return report.finished ? "Every line holds." : "Every line holds so far. Keep going.";
}

export default function CheckPage() {
  return (
    <Suspense fallback={<div className="field field-marigold min-h-dvh" />}>
      <Check />
    </Suspense>
  );
}

function Check() {
  const { token, email } = useToken();
  // "Try it yourself" on an answer opens this page with the question already on line 1.
  const given = useSearchParams();
  const line = given.get("line");
  const [text, setText] = useState(line ? line + "\n" : "");
  const [task, setTask] = useState(TASKS.some((option) => option.value === given.get("task")) ? given.get("task")! : "auto");
  const [report, setReport] = useState<CheckReport | null>(null);
  const [showWhy, setShowWhy] = useState(false);
  const [busy, setBusy] = useState<"check" | "photo" | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [checks, setChecks] = useState(0);
  const area = useRef<HTMLTextAreaElement>(null);

  const result = useRef<HTMLElement>(null);

  // On a phone the marked page is below the keyboard, so bring it up.
  useEffect(() => {
    if (checks && window.innerWidth < 1024) result.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [checks]);

  function press(insert: string) {
    const box = area.current;
    if (!box) return;
    const at = box.selectionStart;
    setText(text.slice(0, at) + insert + text.slice(box.selectionEnd));
    const caret = at + insert.length - (insert === "()" ? 1 : 0);
    requestAnimationFrame(() => {
      box.focus();
      box.setSelectionRange(caret, caret);
    });
  }

  function start(nextText: string, nextTask = "auto") {
    setText(nextText);
    setTask(nextTask);
    setReport(null);
    setShowWhy(false);
    setMessage(null);
  }

  async function check() {
    const lines = text.split("\n").filter((line) => line.trim());
    if (lines.length < 2) {
      setMessage("Write the question on the first line and at least one step below it.");
      return;
    }
    setBusy("check");
    setMessage(null);
    try {
      setReport(await checkWorking(token, lines, task));
      setChecks((count) => count + 1);
      setShowWhy(false);
    } catch (error) {
      setReport(null);
      setMessage(error instanceof Error ? error.message : "Could not check this working.");
    } finally {
      setBusy(null);
    }
  }

  async function readPhoto(file: File | undefined) {
    if (!file || !token) return;
    setBusy("photo");
    setMessage(null);
    try {
      const { lines } = await readWorking(token, file);
      start(lines.join("\n"));
      setMessage(
        lines.length
          ? "Compare this with your page before checking. Fix anything I misread, but keep your own mistakes."
          : "I could not read any lines. Try a sharper, closer photo."
      );
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not read the photo.");
    } finally {
      setBusy(null);
    }
  }

  const mistake = report?.misconception;
  const mood: Mood = busy
    ? "thinking"
    : report?.verdict === "wrong"
      ? "oops"
      : report?.verdict === "correct"
        ? "proud"
        : report || message
          ? "thinking"
          : "happy";
  const opening = line ? "Now you try. Write your steps under the question." : "Show me your steps. I will read them one line at a time.";
  const says = busy
    ? busy === "photo"
      ? "Reading your page…"
      : "Reading your steps…"
    : report
      ? headline(report)
      : (message ?? opening);

  return (
    <div className="field field-marigold min-h-dvh overflow-x-clip pb-24">
      <Header email={email} />
      <main className="mx-auto w-full max-w-6xl px-4 py-6">
        <h1 className="text-4xl sm:text-5xl">Check my working</h1>
        <p className="mt-2 max-w-[42rem] text-lg">
          Put the question on the first line and each step on its own line. Write all the roots together, like x = 2 or x = 3.
        </p>

        <div className="mt-7 grid items-start gap-x-10 gap-y-10 lg:grid-cols-2">
          <form
            onSubmit={(event) => {
              event.preventDefault();
              check();
            }}
          >
            <div role="group" aria-label="Examples" className="mb-4 flex flex-wrap items-center gap-2.5">
              <span className="mr-1">Try one:</span>
              {EXAMPLES.map((example) => (
                <button
                  key={example.name}
                  type="button"
                  onClick={() => start(example.lines.join("\n"), example.task)}
                  className="key key-white key-small"
                >
                  {example.name}
                </button>
              ))}
            </div>
            <div className="sheet relative overflow-hidden shadow-[0_6px_0_rgb(20_24_61/0.18)]">
              <label htmlFor="working" className="sr-only">
                Your working, one step per line
              </label>
              <textarea
                ref={area}
                id="working"
                value={text}
                onChange={(event) => setText(event.target.value)}
                rows={7}
                spellCheck={false}
                autoCapitalize="off"
                autoCorrect="off"
                placeholder={"x^2 = 5x\nx = 5"}
                className="notebook-input block w-full resize-y px-5 font-hand text-2xl text-pen outline-none"
              />
              {busy ? <div aria-hidden="true" className="scan absolute inset-x-0 top-0 h-1 bg-red-pen" /> : null}
              <div role="group" aria-label="Maths signs" className="grid grid-cols-5 gap-2 bg-desk p-3 sm:grid-cols-10">
                {KEYS.map((key) => (
                  <button key={key.label} type="button" aria-label={`Insert ${key.label}`} onClick={() => press(key.insert)} className="key key-white key-small px-0 text-lg">
                    {key.label}
                  </button>
                ))}
              </div>
            </div>
            <p className="mt-4 text-[0.95rem]">
              Powers: x^2. Roots: sqrt(x). Integrals: int x^2 dx, or int_0^1 x^2 dx.
            </p>
            <div className="mt-4 flex flex-wrap items-end gap-4">
              <div>
                <label htmlFor="task" className="block text-[0.95rem]">
                  Type of question
                </label>
                <select
                  id="task"
                  value={task}
                  onChange={(event) => setTask(event.target.value)}
                  className="mt-1 h-11 rounded-xl px-3"
                >
                  {TASKS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </div>
              <button type="submit" disabled={busy !== null} className="key text-lg">
                {busy === "check" ? "Checking…" : "Check my working"}
              </button>
            </div>
            <div className="mt-6 text-[0.95rem]">
              {token ? (
                <label className="block">
                  <span>{busy === "photo" ? "Reading your photo…" : "Or photograph your page:"}</span>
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
                <p>Sign in to photograph your page instead of typing.</p>
              )}
            </div>
          </form>

          <section ref={result} aria-live="polite" className="relative scroll-mt-4">
            {report?.verdict === "correct" && report.finished ? <Confetti key={checks} /> : null}
            <div className="flex items-end gap-5">
              <Aditi mood={mood} look={busy || !report ? [-8, 1] : [1, 8]} className="w-28 shrink-0 sm:w-40" />
              <h2 key={says} className="rise speech mb-6 min-w-0 flex-1 text-xl sm:text-2xl">
                {says}
              </h2>
            </div>
            {report ? (
              <div key={checks} className="-mt-1">
                <Notebook marking lines={report.steps} />
                {message ? <p className="sheet mt-5 p-4">{message}</p> : null}
                {report.missing_constant && report.verdict === "correct" ? (
                  <p className="mt-5 text-lg">One thing is missing: an indefinite integral needs + C.</p>
                ) : null}
                {report.verdict === "wrong" ? (
                  <div className="rise mt-6 space-y-5" style={{ "--wait": `${report.steps.length * 170 + 250}ms` } as React.CSSProperties}>
                    <p className="text-xl font-medium">
                      {mistake?.hint ?? "Do this step again slowly. What did you do to each side, or to each term?"}
                    </p>
                    {showWhy ? (
                      <div className="sheet rise p-5">
                        {mistake ? (
                          <p className="text-lg">
                            <strong>{mistake.name}.</strong> {mistake.idea}
                          </p>
                        ) : (
                          <p>I know this line is wrong, but I do not recognise the reason.</p>
                        )}
                        {report.witness ? (
                          <p className="mt-3">
                            <strong>Proof:</strong> <MathText>{report.witness}</MathText>
                          </p>
                        ) : null}
                      </div>
                    ) : (
                      <button type="button" onClick={() => setShowWhy(true)} className="key key-white">
                        Show me what went wrong
                      </button>
                    )}
                    {report.practice ? (
                      <div>
                        <p>Fixed it? Try a similar one:</p>
                        <button
                          type="button"
                          onClick={() => start(report.practice!.question + "\n")}
                          className="key key-white mt-2 font-hand text-2xl text-pen"
                        >
                          <MathText>{report.practice.question}</MathText>
                        </button>
                      </div>
                    ) : null}
                  </div>
                ) : null}
              </div>
            ) : null}
          </section>
        </div>
      </main>
    </div>
  );
}
