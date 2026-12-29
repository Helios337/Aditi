import type { CSSProperties, ReactNode } from "react";

import { MathText } from "@/components/MathText";
import type { StepStatus } from "@/lib/types";

export interface NotebookLine {
  text: string;
  status?: StepStatus;
  note?: ReactNode;
}

const MARKS: Record<StepStatus, { sign: string; label: string; colour: string }> = {
  start: { sign: "Q", label: "Question", colour: "text-muted" },
  ok: { sign: "✓", label: "Holds", colour: "text-tick" },
  warn: { sign: "!", label: "Check at the end", colour: "text-pencil" },
  wrong: { sign: "✗", label: "First wrong step", colour: "text-red-pen" },
  wrong_again: { sign: "✗", label: "Another slip", colour: "text-red-pen" },
  follows: { sign: "✓", label: "Right method, carried on", colour: "text-pencil" },
  unchecked: { sign: "?", label: "Not checked", colour: "text-muted" },
  unreadable: { sign: "?", label: "Could not read", colour: "text-pencil" },
};

export function Notebook({
  lines,
  onPick,
  picked,
  marking = false,
}: {
  lines: NotebookLine[];
  onPick?: (line: number) => void;
  picked?: number | null;
  /** Play the marks in turn. Give the notebook a new key to play them again. */
  marking?: boolean;
}) {
  return (
    <ol className={`notebook ${marking ? "marking" : ""}`}>
      {lines.map((line, index) => {
        const number = index + 1;
        const mark = line.status ? MARKS[line.status] : null;
        const written = (
          <span
            className={`font-hand text-xl leading-snug sm:text-2xl ${line.status === "wrong" ? "font-bold text-red-pen" : "text-pen"}`}
          >
            <MathText>{line.text}</MathText>
          </span>
        );
        return (
          <li
            key={index}
            className={`notebook-row flex ${line.status === "wrong" ? "row-wrong bg-red-pen/8" : ""}`}
            style={{ "--i": index } as CSSProperties}
          >
            <span
              className={`flex w-[3.25rem] shrink-0 items-center justify-center text-lg font-semibold ${mark?.colour ?? "text-muted"}`}
            >
              <span aria-hidden="true" className="mark inline-block">
                {mark?.sign ?? number}
              </span>
              <span className="sr-only">
                Line {number}
                {mark ? `: ${mark.label}` : ""}
              </span>
            </span>
            {onPick ? (
              <button
                type="button"
                onClick={() => onPick(number)}
                aria-pressed={picked === number}
                className={`min-w-0 flex-1 cursor-pointer px-4 py-2 text-left break-words notebook-pick ${picked === number ? "bg-desk" : ""}`}
              >
                {written}
              </button>
            ) : (
              <div className="min-w-0 flex-1 px-4 py-2 break-words">
                {written}
                {line.note ? <p className="mt-1 text-[0.95rem] text-muted">{line.note}</p> : null}
              </div>
            )}
            {line.status === "wrong" ? (
              <svg className="crack" viewBox="0 0 300 11" preserveAspectRatio="none" aria-hidden="true">
                <path
                  d="M0 5 L22 3 L31 9 L58 2 L72 8 L101 4 L112 10 L139 1 L153 8 L184 4 L196 9 L225 2 L238 8 L268 3 L279 9 L300 5"
                  fill="none"
                  stroke="var(--red-pen)"
                  strokeWidth="3"
                  vectorEffect="non-scaling-stroke"
                />
              </svg>
            ) : null}
          </li>
        );
      })}
    </ol>
  );
}
