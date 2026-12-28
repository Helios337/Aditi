import Link from "next/link";

import { Header } from "@/components/Header";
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

const TOPICS = [
  { name: "Equations", sample: "sqrt(x + 2) = x" },
  { name: "Inequalities", sample: "(x + 1)/(x - 2) > 2" },
  { name: "Derivatives", sample: "y = x^2 sin(x)" },
  { name: "Integrals", sample: "∫_0^2 |x - 1| dx" },
  { name: "Limits", sample: "lim x→0 sin(3x)/x" },
  { name: "Logarithms", sample: "ln(x) + ln(x + 3) = ln(28)" },
  { name: "Trigonometry", sample: "cos(2x) + 5sin^2(x)" },
  { name: "Maxima, series and determinants", sample: "max of x^3 - 3x on [0, 2]" },
];

export default function Home() {
  return (
    <main>
      <div className="field field-marigold relative overflow-hidden">
        <Header />
        <section className="mx-auto grid max-w-6xl items-center gap-10 px-4 pt-6 pb-24 lg:grid-cols-[1fr_1.05fr] lg:pt-2">
          <div>
            <h1 className="rise text-[2.75rem] sm:text-6xl">Find the line where it went wrong.</h1>
            <p className="rise mt-5 max-w-[34rem] text-lg" style={{ "--wait": "90ms" } as React.CSSProperties}>
              An answer key only tells you that you are wrong. Aditi checks every step of your maths, shows you the one
              that broke, and lets you fix it yourself.
            </p>
            <div className="rise mt-8 flex flex-wrap gap-4" style={{ "--wait": "180ms" } as React.CSSProperties}>
              <Link href="/check" className="key text-lg">
                Check my working
              </Link>
              <Link href="/teach" className="key key-white text-lg">
                Teach Aditi
              </Link>
            </div>
            <p className="mt-5">No account needed. Type your steps and go.</p>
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
            Teach her JEE problems
          </Link>
        </div>
      </section>

      <section className="field field-board">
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

      <section className="field field-paper">
        <div className="mx-auto max-w-6xl px-4 py-16 lg:py-20">
          <div className="grid gap-x-14 gap-y-4 lg:grid-cols-2">
            <h2 className="text-4xl sm:text-5xl">Checked by algebra, not guessed by AI.</h2>
            <p className="max-w-[38rem] text-lg text-muted">
              Algebra software compares each line with the one before it, so no AI model judges your work. When Aditi says
              a step is wrong, she can usually show you a number that proves it. When she cannot check a line, she says so.
            </p>
          </div>
          <ul className="mt-12 grid gap-x-8 gap-y-7 sm:grid-cols-2 lg:grid-cols-4">
            {TOPICS.map((topic) => (
              <li key={topic.name}>
                <p className="font-hand text-2xl text-pen">
                  <MathText>{topic.sample}</MathText>
                </p>
                <p className="mt-1 font-semibold">{topic.name}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section aria-label="Start" className="field field-marigold pb-20 sm:pb-0">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-6 px-4 py-10">
          <p className="font-display text-3xl font-bold">Got a page that went wrong?</p>
          <Link href="/check" className="key text-lg">
            Check my working
          </Link>
        </div>
      </section>
    </main>
  );
}
