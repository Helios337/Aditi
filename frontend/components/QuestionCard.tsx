import Link from "next/link";

import { ConfidenceBadge } from "@/components/ConfidenceBadge";
import { Prose } from "@/components/MathText";
import type { Question } from "@/lib/types";

export function QuestionCard({ question }: { question: Question }) {
  return (
    <Link
      href={`/question/${question.id}`}
      className="sheet block p-5 transition-transform hover:-translate-y-1"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-lg font-semibold">
            {question.topic || question.subject || "Question"}
          </p>
          <p className="mt-1 line-clamp-2 text-muted">
            {question.ocr_text || "No text was read from this photo."}
          </p>
        </div>
        <ConfidenceBadge flag={question.confidence_flag} reviewed={question.reviewed} web={!question.verified} />
      </div>
      <div className="mt-3 flex items-end justify-between gap-4 text-[0.9rem] text-muted">
        <span>{question.final_answer ? <Prose chemistry={question.subject === "chemistry"}>{question.final_answer}</Prose> : question.status}</span>
        <span>{question.created_at ? new Date(question.created_at).toLocaleString() : ""}</span>
      </div>
    </Link>
  );
}
