import Link from "next/link";

import { ConfidenceBadge } from "@/components/ConfidenceBadge";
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
            {question.ocr_text || "Reading your photo…"}
          </p>
        </div>
        <ConfidenceBadge flag={question.confidence_flag} />
      </div>
      <div className="mt-3 flex items-center justify-between text-[0.9rem] text-muted">
        <span className="capitalize">{question.status}</span>
        <span>{question.created_at ? new Date(question.created_at).toLocaleString() : ""}</span>
      </div>
    </Link>
  );
}
