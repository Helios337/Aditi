import Link from "next/link";

import { Header } from "@/components/Header";
import { Notebook } from "@/components/Notebook";

const WAYS = [
  {
    href: "/check",
    title: "Check my working",
    text: "Type your steps or photograph them. Aditi marks the first line that breaks and asks a question that helps you fix it.",
  },
  {
    href: "/teach",
    title: "Teach Aditi",
    text: "Now Aditi makes the mistake. Find it, say what she got wrong, and write the correct line.",
  },
  {
    href: "/teacher",
    title: "Teacher view",
    text: "See which mistakes your class shares, who is making them, and a five-minute starter for the next lesson.",
  },
];

export default function Home() {
  return (
    <>
      <Header />
      <main className="mx-auto w-full max-w-6xl px-4 pb-16">
        <section className="grid items-center gap-10 py-12 lg:grid-cols-2 lg:py-20">
          <div>
            <h1 className="text-4xl font-semibold tracking-tight text-balance sm:text-5xl">
              Find the line where it went wrong.
            </h1>
            <p className="mt-5 max-w-prose text-lg text-muted">
              An answer key tells you that you are wrong. Aditi checks every step of your maths, shows you which one
              broke, and lets you fix it yourself.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/check" className="rounded-md bg-pen px-5 py-3 font-medium text-white hover:bg-ink">
                Check my working
              </Link>
              <Link href="/teach" className="rounded-md bg-page px-5 py-3 font-medium text-pen hover:text-ink">
                Teach Aditi
              </Link>
            </div>
            <p className="mt-4 text-sm text-muted">No account needed for typed working.</p>
          </div>
          <Notebook
            lines={[
              { text: "x^2 = 5x", status: "start" },
              { text: "x = 5", status: "wrong", note: "You divided both sides by something. Could that something be zero?" },
            ]}
          />
        </section>

        <section aria-label="Ways to use Aditi" className="grid gap-x-10 gap-y-8 md:grid-cols-3">
          {WAYS.map((way) => (
            <div key={way.href}>
              <h2 className="text-lg font-semibold">
                <Link href={way.href} className="text-pen underline decoration-rule decoration-2 underline-offset-4 hover:decoration-pen">
                  {way.title}
                </Link>
              </h2>
              <p className="mt-2 text-muted">{way.text}</p>
            </div>
          ))}
        </section>

        <section className="mt-16 max-w-prose">
          <h2 className="text-lg font-semibold">How Aditi decides</h2>
          <p className="mt-2 text-muted">
            Algebra software compares each line with the one before it, so no AI model judges your work. When Aditi says a
            step is wrong, she can show you a number that proves it. When she cannot check a line, she says so.
          </p>
        </section>
      </main>
    </>
  );
}
