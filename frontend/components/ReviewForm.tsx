"use client";

import { useState } from "react";

import { markReviewed } from "@/lib/api";
import type { Question } from "@/lib/types";

export function ReviewForm({
  question,
  token,
  onSaved,
}: {
  question: Question;
  token: string;
  onSaved: (question: Question) => void;
}) {
  const [answer, setAnswer] = useState(question.final_answer ?? "");
  const [explanation, setExplanation] = useState(question.explanation ?? "");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function save(approve: boolean) {
    setSaving(true);
    setMessage(null);
    setError(null);
    const confidence_flag = approve ? "verified" : "needs_review";
    const final_answer = approve ? answer.trim() : "";
    try {
      await markReviewed(token, question.id, { confidence_flag, final_answer, explanation });
      onSaved({
        ...question,
        confidence_flag,
        explanation: explanation.trim(),
        final_answer: final_answer || null,
        reviewed: true,
        status: approve ? "completed" : question.status,
        verified: question.verified && final_answer === question.final_answer,
      });
      setMessage(approve ? "Saved. The student now sees this answer." : "Saved. The student sees no answer.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "The review was not saved");
    } finally {
      setSaving(false);
    }
  }

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        save(true);
      }}
      className="sheet mt-6 space-y-4 p-6"
    >
      <div>
        <h2 className="text-2xl">Review this answer</h2>
        <p className="mt-1 text-muted">Only admins see this form.</p>
      </div>
      <label className="block font-medium text-ink">
        Answer
        <input
          value={answer}
          maxLength={1000}
          onChange={(event) => setAnswer(event.target.value)}
          className="mt-1 block w-full rounded-xl border border-rule bg-white px-3 py-2 font-normal outline-none ring-pen focus:ring-2"
        />
      </label>
      <label className="block font-medium text-ink">
        Explanation
        <textarea
          value={explanation}
          maxLength={20000}
          rows={6}
          onChange={(event) => setExplanation(event.target.value)}
          className="mt-1 block w-full rounded-xl border border-rule bg-white px-3 py-2 font-normal outline-none ring-pen focus:ring-2"
        />
      </label>
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="submit"
          disabled={saving || !answer.trim()}
          className="key"
        >
          Approve answer
        </button>
        <button
          type="button"
          disabled={saving}
          onClick={() => save(false)}
          className="key key-white"
        >
          Hold back answer
        </button>
        <p role="status" className="text-tick">
          {message}
        </p>
      </div>
      {error ? (
        <p role="alert" className="text-red-pen">
          {error}
        </p>
      ) : null}
    </form>
  );
}
