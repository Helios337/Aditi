"use client";

import { useEffect, useState } from "react";

import { Header } from "@/components/Header";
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
    <>
      <Header email={email} />
      <main className="mx-auto w-full max-w-6xl px-4 py-8">
        <h1 className="text-3xl font-semibold tracking-tight">Teacher view</h1>
        <p className="mt-2 max-w-prose text-muted">Which mistakes your class shares, so you know what to teach next.</p>

        <div className="mt-5 flex flex-wrap items-end gap-x-6 gap-y-4">
          {token ? (
            <>
              <label className="block text-sm text-muted">
                Class
                <select
                  value={chosen ?? SAMPLE}
                  onChange={(event) => setChosen(event.target.value)}
                  className="mt-1 block rounded-md border border-rule px-3 py-2 text-base"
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
                <label className="block text-sm text-muted">
                  New class
                  <input
                    value={name}
                    onChange={(event) => setName(event.target.value)}
                    maxLength={80}
                    placeholder="11-B Maths"
                    className="mt-1 block rounded-md border border-rule px-3 py-2 text-base"
                  />
                </label>
                <button
                  type="submit"
                  disabled={!name.trim()}
                  className="cursor-pointer rounded-md bg-pen px-4 py-2.5 font-medium text-white hover:bg-ink disabled:cursor-default disabled:opacity-60"
                >
                  Create
                </button>
              </form>
            </>
          ) : null}
        </div>

        {error ? (
          <p role="alert" className="mt-5 rounded-md bg-page p-4">
            {error}
          </p>
        ) : null}

        {summary ? (
          <>
            {summary.sample ? (
              <p className="mt-6 rounded-md bg-page p-4 text-sm">
                <strong>Sample data.</strong>{" "}
                These students and their work are invented. The marking is Aditi&apos;s own.
                {token ? "" : " Sign in to create a class of your own."}
              </p>
            ) : (
              <p className="mt-6 rounded-md bg-page p-4">
                Students join with the code <strong className="font-mono tracking-widest">{summary.join_code}</strong> on
                the &quot;Solve a photo&quot; page. You see only work they check after joining.
              </p>
            )}

            {summary.attempts === 0 ? (
              <p className="mt-8 text-muted">No work yet. Mistakes will appear here once students check their working.</p>
            ) : (
              <>
                {summary.starter ? (
                  <section className="mt-8 grid items-start gap-6 lg:grid-cols-2">
                    <div>
                      <h2 className="text-2xl font-semibold">Start the next lesson with this</h2>
                      <p className="mt-2 text-muted">
                        Most shared idea to fix: <strong className="text-ink">{summary.starter.misconception}</strong>. Put
                        this on the board and ask which line is wrong.
                      </p>
                      <p className="mt-4 text-sm text-muted">If the class is stuck, ask:</p>
                      <p className="text-lg">{summary.starter.ask}</p>
                      <button
                        type="button"
                        onClick={() => setShowAnswer((shown) => !shown)}
                        className="mt-4 cursor-pointer text-pen underline underline-offset-4"
                      >
                        {showAnswer ? "Hide the wrong line" : "Mark the wrong line"}
                      </button>
                    </div>
                    <Notebook
                      lines={summary.starter.lines.map((text, index) => ({
                        text,
                        status:
                          showAnswer && index + 1 === summary.starter!.wrong_line
                            ? "wrong"
                            : index === 0
                              ? "start"
                              : undefined,
                      }))}
                    />
                  </section>
                ) : null}

                <section className="mt-12">
                  <h2 className="text-2xl font-semibold">Shared mistakes</h2>
                  <p className="mt-1 text-muted">
                    From {summary.attempts} checked solutions, {summary.correct} of them fully correct.
                  </p>
                  <ul className="mt-4 divide-y divide-rule rounded-md bg-page">
                    {summary.misconceptions.map((item) => (
                      <li key={item.id}>
                        <details>
                          <summary className="flex cursor-pointer flex-wrap items-baseline gap-x-4 px-4 py-3">
                            <span className="font-medium">{item.name}</span>
                            <span className="text-sm text-muted">{item.topic}</span>
                            <span className="ml-auto text-sm">
                              {item.students} of {summary.students.length} students
                            </span>
                          </summary>
                          <div className="grid items-start gap-5 px-4 pb-5 lg:grid-cols-2">
                            <div className="space-y-2">
                              <p>{item.idea}</p>
                              <p className="text-sm text-muted">{item.who.join(", ")}</p>
                            </div>
                            <Notebook
                              lines={item.example.lines.map((text, index) => ({
                                text,
                                status: index + 1 === item.example.wrong_line ? "wrong" : index === 0 ? "start" : undefined,
                              }))}
                            />
                          </div>
                        </details>
                      </li>
                    ))}
                  </ul>
                </section>

                <section className="mt-12">
                  <h2 className="text-2xl font-semibold">Students</h2>
                  <div className="mt-4 overflow-x-auto rounded-md bg-page">
                    <table className="w-full min-w-[34rem] text-left">
                      <thead className="text-sm text-muted">
                        <tr className="border-b border-rule">
                          <th scope="col" className="px-4 py-3 font-medium">Name</th>
                          <th scope="col" className="px-4 py-3 text-right font-medium">Checked</th>
                          <th scope="col" className="px-4 py-3 text-right font-medium">Correct</th>
                          <th scope="col" className="px-4 py-3 font-medium">Most common mistake</th>
                        </tr>
                      </thead>
                      <tbody>
                        {summary.students.map((student, index) => (
                          <tr key={index} className="border-b border-rule last:border-0">
                            <th scope="row" className="px-4 py-3 font-medium">{student.name}</th>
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
              </>
            )}
          </>
        ) : error ? null : (
          <p className="mt-8 text-muted">Loading the class…</p>
        )}
      </main>
    </>
  );
}
