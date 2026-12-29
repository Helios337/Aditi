"use client";

import Link from "next/link";
import { useState } from "react";

import { ConfidenceBadge } from "@/components/ConfidenceBadge";
import { Prose } from "@/components/MathText";
import type { Answer } from "@/lib/types";

/** One answer: the result, what was checked, the steps, and a way to try it yourself. */
export function AnswerSheet({
  answer,
  hintsFirst = false,
  reviewed = false,
  onReveal,
  onPractice,
}: {
  answer: Answer;
  /** Keep the answer covered and show one hint at a time. */
  hintsFirst?: boolean;
  /** A person has checked the answer. */
  reviewed?: boolean;
  onReveal?: () => void;
  onPractice?: (question: string) => void;
}) {
  const [open, setOpen] = useState(!hintsFirst || answer.hints.length === 0);
  const [shown, setShown] = useState(1);
  const chemistry = answer.subject === "chemistry";
  const checkLink = answer.work ? "/check?" + new URLSearchParams(answer.work) : null;

  return (
    <article className="sheet p-5 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <p className="text-muted">
          <span className="capitalize">{answer.subject}</span>
          {answer.topic ? `, ${answer.topic}` : ""}
        </p>
        {open ? <ConfidenceBadge flag={answer.flag} reviewed={reviewed} web={answer.checked_by === "web"} /> : null}
      </div>

      {open ? (
        <>
          <h3 className="sr-only">Answer</h3>
          <p
            className={`mt-3 break-words font-semibold ${(answer.answer?.length ?? 0) > 24 ? "text-xl" : "text-3xl"} ${answer.flag === "needs_review" ? "text-muted" : "text-pen"}`}
          >
            <Prose chemistry={chemistry}>{answer.answer ?? "I could not settle on an answer."}</Prose>
          </p>
          <p className={`mt-2 ${answer.flag === "needs_review" ? "font-medium text-red-pen" : "text-muted"}`}>
            <Prose chemistry={chemistry}>{answer.note}</Prose>
          </p>

          {answer.steps.length > 0 ? (
            <h3 className="mt-7 font-display text-xl font-bold">How to get there</h3>
          ) : null}
          <ol className="mt-3 space-y-4">
            {answer.steps.map((step, index) => (
              <li key={index} className="flex gap-3">
                <span aria-hidden="true" className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-desk text-[0.9rem] font-semibold text-pen">
                  {index + 1}
                </span>
                <div className="min-w-0 break-words">
                  <p className="text-lg leading-snug">
                    <Prose chemistry={chemistry}>{step.text}</Prose>
                  </p>
                  {step.why ? (
                    <p className="mt-1 text-muted">
                      <Prose chemistry={chemistry}>{step.why}</Prose>
                    </p>
                  ) : null}
                </div>
              </li>
            ))}
          </ol>
          {answer.sources?.length ? (
            <div className="mt-6">
              <h3 className="font-display text-xl font-bold">Web pages used</h3>
              <ul className="mt-2 space-y-1">
                {answer.sources.map((source) => (
                  <li key={source.url} className="truncate">
                    <a href={source.url} target="_blank" rel="noopener noreferrer nofollow" className="text-pen underline underline-offset-4">
                      {source.title}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
          {answer.trap ? (
            <p className="mt-6 rounded-xl bg-desk p-4">
              <strong>Watch out.</strong> <Prose chemistry={chemistry}>{answer.trap}</Prose>
            </p>
          ) : null}
        </>
      ) : (
        <>
          <ol className="mt-3 space-y-3" aria-live="polite">
            {answer.hints.slice(0, shown).map((hint, index) => (
              <li key={index} className="rise text-lg">
                <strong>Hint {index + 1}.</strong> <Prose chemistry={chemistry}>{hint}</Prose>
              </li>
            ))}
          </ol>
          <div className="mt-6 flex flex-wrap gap-3">
            {shown < answer.hints.length ? (
              <button type="button" onClick={() => setShown(shown + 1)} className="key">
                Next hint
              </button>
            ) : null}
            <button type="button" onClick={() => {
                setOpen(true);
                onReveal?.();
              }}
              className="key key-white">
              Show the answer
            </button>
          </div>
        </>
      )}

      {checkLink || (open && answer.practice && onPractice) ? (
        <div className="mt-7 border-t border-rule pt-5">
          <h3 className="font-display text-xl font-bold">Now you try</h3>
          {checkLink ? (
            <div className="mt-3">
              <p>Work it out yourself. Aditi reads your steps and finds the first line that goes wrong.</p>
              <Link href={checkLink} className="key key-white mt-3">
                Check my working
              </Link>
            </div>
          ) : null}
          {open && answer.practice && onPractice ? (
            <div className="mt-4">
              <p className="text-lg">
                <Prose chemistry={chemistry}>{answer.practice}</Prose>
              </p>
              <button type="button" onClick={() => onPractice(answer.practice!)} className="key key-white mt-3">
                Try this one with hints
              </button>
            </div>
          ) : null}
        </div>
      ) : null}
    </article>
  );
}
