"use client";

import { useState } from "react";

import { reviewQuestion } from "@/lib/api";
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
      await reviewQuestion(token, question.id, { confidence_flag, final_answer, explanation });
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
      className="mt-6 space-y-4 rounded-2xl border border-indigo-200 bg-white p-6 shadow-sm"
    >
      <div>
        <h2 className="text-lg font-semibold text-zinc-900">Review this answer</h2>
        <p className="mt-1 text-sm text-zinc-500">Only admins see this form.</p>
      </div>
      <label className="block text-sm font-medium text-zinc-700">
        Answer
        <input
          value={answer}
          maxLength={1000}
          onChange={(event) => setAnswer(event.target.value)}
          className="mt-1 block w-full rounded-lg border border-zinc-300 px-3 py-2 font-normal"
        />
      </label>
      <label className="block text-sm font-medium text-zinc-700">
        Explanation
        <textarea
          value={explanation}
          maxLength={20000}
          rows={6}
          onChange={(event) => setExplanation(event.target.value)}
          className="mt-1 block w-full rounded-lg border border-zinc-300 px-3 py-2 font-normal"
        />
      </label>
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="submit"
          disabled={saving || !answer.trim()}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Approve answer
        </button>
        <button
          type="button"
          disabled={saving}
          onClick={() => save(false)}
          className="rounded-lg border border-zinc-300 px-4 py-2 text-sm font-medium text-zinc-700 hover:bg-zinc-50 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Hold back answer
        </button>
        <p role="status" className="text-sm text-emerald-700">
          {message}
        </p>
      </div>
      {error ? (
        <p role="alert" className="text-sm text-rose-600">
          {error}
        </p>
      ) : null}
    </form>
  );
}
