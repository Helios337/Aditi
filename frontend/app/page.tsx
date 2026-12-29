import Link from "next/link";

import { Ask } from "@/components/Ask";
import { MarbleRun } from "@/components/MarbleRun";
import { MathText } from "@/components/MathText";
import { MiniTeach } from "@/components/MiniTeach";

// Counts from the built-in sample class (GET /api/sample-class).
const SHARED = [
  { name: "Inner derivative missing", students: 9 },
  { name: "Divided by something that can be zero", students: 4 },
  { name: "Inequality sign not flipped", students: 3 },
  { name: "Did not check for false roots", students: 3 },
];
const CLASS_SIZE = 12;

// What stands behind an answer, by kind of question.
const CHECKS = [
  { kind: "Maths", sample: "x^2 - 5x + 6 = 0", how: "Algebra software solves it, and a second method has to agree." },
  { kind: "Physics", sample: "v = u + at", how: "The numbers are worked out with their units. A formula with the wrong units is refused." },
  { kind: "Chemistry", sample: "4Fe + 3O2 -> 2Fe2O3", how: "Every atom is counted on both sides of the equation." },
  { kind: "Biology, English and the rest", sample: "Why are leaves green?", how: "Up to Class 10, Aditi looks it up and a second AI compares the answer with the web pages. Above that, a second AI checks it." },
];

export default function Home() {
  return (
    <main>
      <Ask />

      <section className="field field-paper">
        <div className="mx-auto max-w-6xl px-4 py-16 lg:py-20">
          <h2 className="max-w-[44rem] text-4xl sm:text-5xl">She tells you how sure she is.</h2>
          <p className="mt-4 max-w-[40rem] text-lg text-muted">
            A chatbot sounds just as sure when it is wrong. Aditi marks each answer as checked or not checked.
          </p>
          <ul className="mt-12 grid gap-x-10 gap-y-10 sm:grid-cols-2">
            {CHECKS.map((check) => (
              <li key={check.kind}>
                <p className="font-hand text-2xl text-pen">
                  <MathText chemistry={check.kind === "Chemistry"}>{check.sample}</MathText>
                </p>
                <p className="mt-2 text-lg font-semibold">{check.kind}</p>
                <p className="mt-1 max-w-[30rem] text-muted">{check.how}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <div className="field field-marigold relative overflow-hidden">
        <section className="mx-auto grid max-w-6xl items-center gap-10 px-4 pt-16 pb-24 lg:grid-cols-[1fr_1.05fr]">
          <div>
            <h2 className="text-4xl sm:text-5xl">Did it yourself and got it wrong?</h2>
            <p className="mt-5 max-w-[34rem] text-lg">
              Show Aditi your maths steps. She finds the first line that broke, asks a question that helps, and lets you
              fix it yourself.
            </p>
            <Link href="/check" className="key mt-8 text-lg">
              Check my working
            </Link>
          </div>
          <MarbleRun />
        </section>
        <svg viewBox="0 0 1440 60" preserveAspectRatio="none" className="absolute inset-x-0 bottom-[-1px] h-10 w-full" aria-hidden="true">
          <path
            className="wave"
            fill="var(--cobalt)"
            d={`M0 60 V30 ${Array.from({ length: 14 }, () => "q60 -44 120 0 t120 0").join(" ")} V60Z`}
          />
        </svg>
      </div>

      <section className="field field-cobalt relative overflow-hidden">
        <div className="mx-auto max-w-6xl px-4 py-16 lg:py-20">
          <h2 className="max-w-[40rem] text-4xl sm:text-5xl">Now you be the teacher.</h2>
          <p className="mt-3 max-w-[38rem] text-lg">
            Aditi makes the mistakes students really make. Catch her, tell her why, and fix the line.
          </p>
          <div className="mt-10">
            <MiniTeach />
          </div>
          <Link href="/teach" className="key key-marigold mt-10 text-lg">
            Teach Aditi
          </Link>
        </div>
      </section>

      <section className="field field-board pb-20 lg:pb-0">
        <div className="mx-auto grid max-w-6xl items-center gap-x-14 gap-y-10 px-4 py-16 lg:grid-cols-[1fr_1.2fr] lg:py-20">
          <div>
            <h2 className="text-4xl sm:text-5xl">Teachers see what the whole class missed.</h2>
            <p className="mt-4 max-w-[34rem] text-lg">
              Not marks, but reasons. Aditi groups the mistakes a class shares and writes a five-minute starter for the
              next lesson.
            </p>
            <Link href="/teacher" className="key key-white mt-8 text-lg">
              Open the sample class
            </Link>
          </div>
          <div>
            <p className="font-hand text-xl">Students who made each mistake, out of {CLASS_SIZE}</p>
            <ul className="mt-4 space-y-5">
              {SHARED.map((item) => (
                <li key={item.name}>
                  <div className="flex items-baseline justify-between gap-4 font-hand text-xl sm:text-2xl">
                    <span>{item.name}</span>
                    <span>{item.students}</span>
                  </div>
                  <div className="mt-1 h-4 rounded bg-white/15">
                    <div className="grow-in h-4 rounded bg-marigold" style={{ width: `${(item.students / CLASS_SIZE) * 100}%` }} />
                  </div>
                </li>
              ))}
            </ul>
            <p className="mt-4 text-[0.95rem]">Sample class with invented students.</p>
          </div>
        </div>
      </section>
    </main>
  );
}
