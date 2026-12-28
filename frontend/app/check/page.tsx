"use client";

import { useState } from "react";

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

function headline(report: CheckReport): string {
  if (report.verdict === "wrong") return `Line ${report.first_wrong} does not follow.`;
  if (report.verdict === "unclear") return "No mistake found, but some lines were not checked.";
  return report.finished ? "Every line holds." : "Every line holds so far. Keep going.";
}

export default function CheckPage() {
  const { token, email } = useToken();
  const [text, setText] = useState("");
  const [task, setTask] = useState("auto");
  const [report, setReport] = useState<CheckReport | null>(null);
  const [showWhy, setShowWhy] = useState(false);
  const [busy, setBusy] = useState<"check" | "photo" | null>(null);
  const [message, setMessage] = useState<string | null>(null);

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

  return (
    <>
      <Header email={email} />
      <main className="mx-auto w-full max-w-6xl px-4 py-8">
        <h1 className="text-3xl font-semibold tracking-tight">Check my working</h1>
        <p className="mt-2 max-w-prose text-muted">
          Put the question on the first line and each step on its own line. Write all the roots together, like x = 2 or x = 3.
        </p>

        <div className="mt-6 grid gap-8 lg:grid-cols-2">
          <form
            onSubmit={(event) => {
              event.preventDefault();
              check();
            }}
          >
            <div className="mb-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
              <span className="text-muted">Try an example:</span>
              {EXAMPLES.map((example) => (
                <button
                  key={example.name}
                  type="button"
                  onClick={() => start(example.lines.join("\n"), example.task)}
                  className="cursor-pointer py-1 text-pen underline decoration-rule underline-offset-4 hover:decoration-pen"
                >
                  {example.name}
                </button>
              ))}
            </div>
            <label htmlFor="working" className="sr-only">
              Your working, one step per line
            </label>
            <textarea
              id="working"
              value={text}
              onChange={(event) => setText(event.target.value)}
              rows={7}
              spellCheck={false}
              autoCapitalize="off"
              autoCorrect="off"
              placeholder={"x^2 = 5x\nx = 5"}
              className="notebook-input w-full rounded-md px-4 font-hand text-xl text-pen shadow-sm"
            />
            <p className="mt-2 text-sm text-muted">
              Powers: x^2. Roots: sqrt(x). Integrals: int x^2 dx, or int_0^1 x^2 dx.
            </p>
            <div className="mt-4 flex flex-wrap items-end gap-4">
              <div>
                <label htmlFor="task" className="block text-sm text-muted">
                  Type of question
                </label>
                <select
                  id="task"
                  value={task}
                  onChange={(event) => setTask(event.target.value)}
                  className="mt-1 rounded-md border border-rule px-3 py-2"
                >
                  {TASKS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </div>
              <button
                type="submit"
                disabled={busy !== null}
                className="cursor-pointer rounded-md bg-pen px-5 py-2.5 font-medium text-white hover:bg-ink disabled:cursor-wait disabled:opacity-60"
              >
                {busy === "check" ? "Checking…" : "Check my working"}
              </button>
            </div>
            <div className="mt-5 text-sm">
              {token ? (
                <label className="block">
                  <span className="text-muted">{busy === "photo" ? "Reading your photo…" : "Or photograph your page:"}</span>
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
                <p className="text-muted">Sign in to photograph your page instead of typing.</p>
              )}
            </div>
          </form>

          <section aria-live="polite">
            {message ? <p className="mb-4 rounded-md bg-page p-4">{message}</p> : null}
            {report ? (
              <>
                <h2 className={`mb-3 text-2xl font-semibold ${report.verdict === "wrong" ? "text-red-pen" : report.verdict === "correct" ? "text-tick" : ""}`}>
                  {headline(report)}
                </h2>
                <Notebook lines={report.steps} />
                {report.missing_constant && report.verdict === "correct" ? (
                  <p className="mt-4">One thing is missing: an indefinite integral needs + C.</p>
                ) : null}
                {report.verdict === "wrong" ? (
                  <div className="mt-5 space-y-4">
                    <p className="text-lg">
                      {mistake?.hint ?? "Do this step again slowly. What did you do to each side, or to each term?"}
                    </p>
                    {showWhy ? (
                      <div className="rounded-md bg-page p-4">
                        {mistake ? (
                          <p>
                            <strong>{mistake.name}.</strong> {mistake.idea}
                          </p>
                        ) : (
                          <p>I know this line is wrong, but I do not recognise the reason.</p>
                        )}
                        {report.witness ? (
                          <p className="mt-2 text-muted">
                            Proof: <MathText>{report.witness}</MathText>
                          </p>
                        ) : null}
                      </div>
                    ) : (
                      <button
                        type="button"
                        onClick={() => setShowWhy(true)}
                        className="cursor-pointer text-pen underline underline-offset-4"
                      >
                        Show me what went wrong
                      </button>
                    )}
                    {report.practice ? (
                      <p>
                        Fixed it? Try a similar one:{" "}
                        <button
                          type="button"
                          onClick={() => start(report.practice!.question + "\n")}
                          className="cursor-pointer font-hand text-xl text-pen underline underline-offset-4"
                        >
                          <MathText>{report.practice.question}</MathText>
                        </button>
                      </p>
                    ) : null}
                  </div>
                ) : null}
              </>
            ) : message ? null : (
              <p className="text-muted">Your marked page will appear here.</p>
            )}
          </section>
        </div>
      </main>
    </>
  );
}
