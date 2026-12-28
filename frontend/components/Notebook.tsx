import type { ReactNode } from "react";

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
}: {
  lines: NotebookLine[];
  onPick?: (line: number) => void;
  picked?: number | null;
}) {
  return (
    <ol className="notebook">
      {lines.map((line, index) => {
        const number = index + 1;
        const mark = line.status ? MARKS[line.status] : null;
        const written = (
          <span
            className={`font-hand text-xl leading-snug text-pen sm:text-2xl ${line.status === "wrong" ? "red-stroke" : ""}`}
          >
            <MathText>{line.text}</MathText>
          </span>
        );
        return (
          <li key={index} className="notebook-row flex">
            <span
              className={`flex w-[3.25rem] shrink-0 items-center justify-center text-lg font-semibold ${mark?.colour ?? "text-muted"}`}
            >
              <span aria-hidden="true">{mark?.sign ?? number}</span>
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
                className={`min-w-0 flex-1 cursor-pointer px-4 py-2 text-left break-words hover:bg-desk ${picked === number ? "bg-desk" : ""}`}
              >
                {written}
              </button>
            ) : (
              <div className="min-w-0 flex-1 px-4 py-2 break-words">
                {written}
                {line.note ? <p className="mt-1 text-sm text-muted">{line.note}</p> : null}
              </div>
            )}
          </li>
        );
      })}
    </ol>
  );
}
