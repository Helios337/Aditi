"use client";

import { useEffect, useState } from "react";

import { Header } from "@/components/Header";
import { MathText } from "@/components/MathText";
import { Notebook } from "@/components/Notebook";
import { createClass, getClass, getSampleClass, listClasses } from "@/lib/api";
import type { ClassRoom, ClassSummary } from "@/lib/types";
import { useToken } from "@/lib/useToken";

const SAMPLE = "sample";

export default function TeacherPage() {
  const { token, email, ready } = useToken();
  const [classes, setClasses] = useState<ClassRoom[]>([]);
  const [chosen, setChosen] = useState<string | null>(null);
  const [summary, setSummary] = useState<ClassSummary | null>(null);
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [showAnswer, setShowAnswer] = useState(false);

  useEffect(() => {
    if (!ready) return;
    let active = true;
    async function load() {
      try {
        const mine = token ? await listClasses(token) : [];
        if (!active) return;
        setClasses(mine);
        setChosen(mine[0]?.id ?? SAMPLE);
      } catch (err) {
        if (!active) return;
        setChosen(SAMPLE);
        setError(err instanceof Error ? err.message : "Could not load your classes.");
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [ready, token]);

  useEffect(() => {
    if (!chosen) return;
    let active = true;
    const request = chosen === SAMPLE || !token ? getSampleClass() : getClass(token, chosen);
    request
      .then((data) => {
        if (!active) return;
        setSummary(data);
        setShowAnswer(false);
      })
      .catch((err) => active && setError(err instanceof Error ? err.message : "Could not load this class."));
    return () => {
      active = false;
    };
  }, [chosen, token]);

  async function addClass(event: React.FormEvent) {
    event.preventDefault();
    if (!token || !name.trim()) return;
    try {
      const room = await createClass(token, name.trim());
      setClasses((list) => [room, ...list]);
      setChosen(room.id);
      setName("");
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create the class.");
    }
  }

  return (
    <div className="field field-board min-h-dvh">
      <Header email={email} />
      <main>
        <div className="mx-auto w-full max-w-6xl px-4 pt-6 pb-14">
        <h1 className="text-4xl sm:text-5xl">Teacher view</h1>
        <p className="mt-2 max-w-[36rem] text-lg">Which mistakes your class shares, so you know what to teach next.</p>

        <div className="mt-5 flex flex-wrap items-end gap-x-6 gap-y-4">
          {token ? (
            <>
              <label className="block text-[0.95rem]">
                Class
                <select
                  value={chosen ?? SAMPLE}
                  onChange={(event) => setChosen(event.target.value)}
                  className="mt-1 block h-11 rounded-xl px-3 text-base"
                >
                  {classes.map((room) => (
                    <option key={room.id} value={room.id}>
                      {room.name}
                    </option>
                  ))}
                  <option value={SAMPLE}>Sample class</option>
                </select>
              </label>
              <form onSubmit={addClass} className="flex items-end gap-2">
                <label className="block text-[0.95rem]">
                  New class
                  <input
                    value={name}
                    onChange={(event) => setName(event.target.value)}
                    maxLength={80}
                    placeholder="11-B Maths"
                    className="mt-1 block h-11 rounded-xl px-3 text-base"
                  />
                </label>
                <button
                  type="submit"
                  disabled={!name.trim()}
                  className="key key-marigold"
                >
                  Create
                </button>
              </form>
            </>
          ) : null}
        </div>

        {error ? (
          <p role="alert" className="sheet mt-5 p-4">
            {error}
          </p>
        ) : null}

        {summary ? (
          <>
            {summary.sample ? (
              <p className="mt-4 text-[0.95rem]">
                <strong>Sample data.</strong>{" "}
                These students and their work are invented. The marking is Aditi&apos;s own.
                {token ? "" : " Sign in to create a class of your own."}
              </p>
            ) : (
              <p className="sheet mt-6 p-4">
                Students join with the code <strong className="font-mono tracking-widest">{summary.join_code}</strong> on
                the &quot;Solve a photo&quot; page. You see only work they check after joining.
              </p>
            )}

            {summary.attempts === 0 ? (
              <p className="mt-8 text-lg">No work yet. Mistakes will appear here once students check their working.</p>
            ) : (
              <>
                {summary.starter ? (
                  <section className="mt-8 grid items-center gap-x-12 gap-y-8 lg:grid-cols-2">
                    <div>
                      <h2 className="text-3xl">Start the next lesson with this</h2>
                      <p className="mt-3 text-lg">
                        Most shared idea to fix: <strong className="text-marigold">{summary.starter.misconception}</strong>.
                        Put this on the board and ask which line is wrong.
                      </p>
                      <p className="mt-5">If the class is stuck, ask:</p>
                      <p className="mt-1 text-xl font-medium">{summary.starter.ask}</p>
                      <button type="button" onClick={() => setShowAnswer((shown) => !shown)} className="key key-marigold mt-6">
                        {showAnswer ? "Hide the wrong line" : "Mark the wrong line"}
                      </button>
                    </div>
                    <Blackboard lines={summary.starter.lines} wrong={showAnswer ? summary.starter.wrong_line : null} />
                  </section>
                ) : null}
              </>
            )}
          </>
        ) : error ? null : (
          <p className="mt-8 text-lg">Loading the class…</p>
        )}
        </div>
        {summary && summary.attempts > 0 ? <Report summary={summary} /> : null}
      </main>
    </div>
  );
}

/** The starter problem, chalked up and ready to project. */
function Blackboard({ lines, wrong }: { lines: string[]; wrong: number | null }) {
  return (
    <ol className="rounded-2xl border-[10px] border-[#c98a3a] bg-[#0b3a2c] px-6 py-6 font-hand text-2xl sm:text-4xl">
      {lines.map((text, index) => (
        <li
          key={index}
          className={`rise py-3 break-words ${index + 1 === wrong ? "font-bold text-[#ffa3a3]" : ""}`}
          style={{ "--wait": `${index * 260}ms` } as React.CSSProperties}
        >
          <MathText>{text}</MathText>
          {index + 1 === wrong ? <span role="img" aria-label="wrong line"> ✗</span> : null}
        </li>
      ))}
    </ol>
  );
}

function Report({ summary }: { summary: ClassSummary }) {
  const size = summary.students.length;
  return (
    <div className="field field-paper pb-28">
      <div className="mx-auto w-full max-w-6xl px-4 py-14">
        <section>
          <h2 className="text-3xl">Shared mistakes</h2>
          <p className="mt-2 text-lg text-muted">
            From {summary.attempts} checked solutions, {summary.correct} of them fully correct. Open a mistake to see who made it.
          </p>
          <ul className="mt-6 space-y-2">
            {summary.misconceptions.map((item, index) => (
              <li key={item.id}>
                <details className="group rounded-2xl open:bg-desk">
                  <summary className="cursor-pointer list-none rounded-2xl px-4 py-3 hover:bg-desk">
                    <span className="flex flex-wrap items-baseline gap-x-3">
                      <span className="text-lg font-semibold">{item.name}</span>
                      <span className="text-[0.95rem] text-muted">{item.topic}</span>
                      <span className="ml-auto">
                        {item.students} of {size} students
                      </span>
                    </span>
                    <span className="mt-2 block h-4 rounded bg-rule/60">
                      <span
                        className="grow block h-4 rounded bg-cobalt"
                        style={{ width: `${(item.students / size) * 100}%`, "--wait": `${index * 80}ms` } as React.CSSProperties}
                      />
                    </span>
                  </summary>
                  <div className="grid items-start gap-6 px-4 pt-3 pb-6 lg:grid-cols-2">
                    <div className="space-y-2">
                      <p className="text-lg">{item.idea}</p>
                      <p className="text-muted">{item.who.join(", ")}</p>
                    </div>
                    <Notebook
                      lines={item.example.lines.map((text, line) => ({
                        text,
                        status: line + 1 === item.example.wrong_line ? "wrong" : line === 0 ? "start" : undefined,
                      }))}
                    />
                  </div>
                </details>
              </li>
            ))}
          </ul>
        </section>

        <section className="mt-14">
          <h2 className="text-3xl">Students</h2>
          <div role="region" aria-label="Students table" tabIndex={0} className="mt-5 overflow-x-auto">
            <table className="w-full min-w-[34rem] text-left">
              <thead className="text-[0.95rem] text-muted">
                <tr className="border-b-2 border-ink">
                  <th scope="col" className="px-4 py-3 font-medium">Name</th>
                  <th scope="col" className="px-4 py-3 text-right font-medium">Checked</th>
                  <th scope="col" className="px-4 py-3 text-right font-medium">Correct</th>
                  <th scope="col" className="px-4 py-3 font-medium">Most common mistake</th>
                </tr>
              </thead>
              <tbody>
                {summary.students.map((student, index) => (
                  <tr key={index} className="border-b border-rule last:border-0">
                    <th scope="row" className="px-4 py-3 font-semibold">{student.name}</th>
                    <td className="px-4 py-3 text-right tabular-nums">{student.attempts}</td>
                    <td className="px-4 py-3 text-right tabular-nums">{student.correct}</td>
                    <td className="px-4 py-3">
                      {student.focus ? `${student.focus}${student.repeats > 1 ? ` (${student.repeats} times)` : ""}` : "None"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  );
}
