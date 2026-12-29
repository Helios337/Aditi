"use client";

import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { AnswerSheet } from "@/components/AnswerSheet";
import { ConfidenceBadge } from "@/components/ConfidenceBadge";
import { Header } from "@/components/Header";
import { ReviewForm } from "@/components/ReviewForm";
import { getQuestion } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import type { Answer, Question } from "@/lib/types";

/** The saved answer with the reviewer's changes. An answer that was held back shows no result and no steps. */
function reviewedAnswer(question: Question, answer: Answer): Answer {
  const heldBack = question.confidence_flag === "needs_review";
  const lines = heldBack ? [] : (question.explanation ?? "").split("\n").filter((line) => line.trim());
  return {
    ...answer,
    answer: question.final_answer ?? null,
    flag: question.confidence_flag,
    note: heldBack ? "A person has reviewed this answer and held it back." : "A person has reviewed this answer.",
    steps: lines.map((line, index) => {
      const text = line.replace(/^\d+\.\s+/, "");
      const original = answer.steps[index];
      return { text, why: original?.text === text ? original.why : "" };
    }),
    trap: heldBack ? null : answer.trap,
  };
}

export default function QuestionPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const [question, setQuestion] = useState<Question | null>(null);
  const [email, setEmail] = useState<string | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    let interval: ReturnType<typeof setInterval> | undefined;

    async function load() {
      const supabase = createClient();
      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session) {
        router.push("/login");
        return;
      }

      if (active) {
        setEmail(session.user.email ?? null);
        setToken(session.access_token);
      }

      try {
        const data = await getQuestion(session.access_token, params.id);
        if (active) {
          setQuestion(data);
          setError(null);
        }
        if (data.status === "pending" || data.status === "processing") {
          interval = setInterval(async () => {
            const updated = await getQuestion(session.access_token, params.id);
            if (active) setQuestion(updated);
            if (updated.status === "completed" || updated.status === "failed") {
              clearInterval(interval);
            }
          }, 3000);
        }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Failed to load question");
      }
    }

    load();
    return () => {
      active = false;
      if (interval) clearInterval(interval);
    };
  }, [params.id, router]);

  return (
    <div className="field field-marigold min-h-dvh pb-24">
      <Header email={email} />
      <main className="mx-auto max-w-3xl px-4 py-8">
        {error ? <p className="sheet p-4 text-red-pen">{error}</p> : null}
        {!question ? (
          error ? null : <p className="text-lg">Loading question…</p>
        ) : question.answer ? (
          <>
            <p className="speech mb-6 text-lg before:hidden">{question.answer.question}</p>
            <AnswerSheet
              answer={question.reviewed ? reviewedAnswer(question, question.answer) : question.answer}
              reviewed={question.reviewed}
            />
          </>
        ) : (
          <article className="sheet space-y-6 p-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-muted capitalize">{question.status}</p>
                <h1 className="text-3xl">
                  {question.topic || "Your question"}
                </h1>
              </div>
              <ConfidenceBadge flag={question.confidence_flag} reviewed={question.reviewed} />
            </div>

            {question.image_url ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={question.image_url}
                alt="Uploaded question"
                className="max-h-96 w-full rounded-xl border border-rule object-contain"
              />
            ) : null}

            <section>
              <h2 className="text-xl">What Aditi read</h2>
              <pre className="mt-2 whitespace-pre-wrap rounded-xl bg-desk p-4 font-hand text-lg text-pen">
                {question.ocr_text || "Reading your photo…"}
              </pre>
            </section>

            {question.final_answer ? (
              <section>
                <h2 className="text-xl">Answer</h2>
                <p className="mt-2 rounded-xl bg-emerald-50 p-4 text-2xl font-semibold text-emerald-900">
                  {question.final_answer}
                </p>
              </section>
            ) : question.status === "failed" ? (
              <section className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
                <p className="font-medium">Processing failed</p>
                <p className="mt-2">{question.error_message || "Please try uploading again."}</p>
              </section>
            ) : question.confidence_flag === "needs_review" ? (
              <section className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
                This answer needs manual review. Working explanation is shown below, but no verified
                final answer is displayed yet.
              </section>
            ) : null}

            {question.explanation ? (
              <section>
                <h2 className="text-xl">Explanation</h2>
                <div className="mt-2 whitespace-pre-wrap text-ink">
                  {question.explanation}
                </div>
              </section>
            ) : null}

            {question.error_message && question.status !== "failed" ? (
              <p className="text-sm text-rose-600">{question.error_message}</p>
            ) : null}

            <div className="flex flex-wrap gap-3 text-[0.9rem] text-muted">
              {question.solver_used ? <span>Solver: {question.solver_used}</span> : null}
              {question.ocr_confidence != null ? (
                <span>OCR confidence: {(question.ocr_confidence * 100).toFixed(0)}%</span>
              ) : null}
              {question.verified ? <span>Calculation checked twice. Compare the question text with your photo.</span> : null}
            </div>
          </article>
        )}
        {question?.can_review && token ? <ReviewForm question={question} token={token} onSaved={setQuestion} /> : null}
      </main>
    </div>
  );
}
