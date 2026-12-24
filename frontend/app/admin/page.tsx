"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { ConfidenceBadge } from "@/components/ConfidenceBadge";
import { Header } from "@/components/Header";
import { listAdminQuestions, reviewQuestion } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import { isWorking, type AdminQuestionSummary } from "@/lib/types";

/** Answers that nobody and nothing has checked yet, and questions without an answer. */
function isOpen(question: AdminQuestionSummary) {
  return !question.reviewed && !isWorking(question.status) && question.confidence_flag !== "verified";
}

export default function AdminPage() {
  const router = useRouter();
  const [email, setEmail] = useState<string | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [questions, setQuestions] = useState<AdminQuestionSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [showAll, setShowAll] = useState(false);

  useEffect(() => {
    async function load() {
      const supabase = createClient();
      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session) {
        router.push("/login");
        return;
      }

      setEmail(session.user.email ?? null);
      setToken(session.access_token);

      try {
        const data = await listAdminQuestions(session.access_token);
        setQuestions(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Admin access failed");
      } finally {
        setLoading(false);
      }
    }

    load();
  }, [router]);

  async function handleApprove(id: string) {
    if (!token) return;
    try {
      await reviewQuestion(token, id, { confidence_flag: "verified" });
      setQuestions((current) =>
        current.map((question) =>
          question.id === id ? { ...question, reviewed: true, confidence_flag: "verified" } : question
        )
      );
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "The answer was not approved");
    }
  }

  const open = questions.filter(isOpen);
  const shown = showAll ? questions : open;

  return (
    <div className="min-h-screen bg-zinc-50">
      <Header email={email} />
      <main className="mx-auto max-w-5xl px-4 py-8">
        <div className="mb-6">
          <h1 className="text-2xl font-semibold text-zinc-900">Review queue</h1>
          <p className="mt-1 text-sm text-zinc-500">
            Open a question to correct its answer, approve it or hold it back.
          </p>
        </div>

        {loading ? <p className="text-sm text-zinc-500">Loading...</p> : null}
        {error ? (
          <p role="alert" className="mb-4 text-sm text-rose-600">
            {error}
          </p>
        ) : null}

        {questions.length > 0 ? (
          <div className="mb-4 flex gap-2" role="group" aria-label="Show">
            {[
              { all: false, label: `To review (${open.length})` },
              { all: true, label: `All (${questions.length})` },
            ].map(({ all, label }) => (
              <button
                key={label}
                type="button"
                aria-pressed={showAll === all}
                onClick={() => setShowAll(all)}
                className={`rounded-lg border px-3 py-1.5 text-sm ${
                  showAll === all
                    ? "border-indigo-600 bg-indigo-50 font-medium text-indigo-700"
                    : "border-zinc-200 bg-white text-zinc-700 hover:bg-zinc-50"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        ) : null}

        <div
          hidden={loading || (error !== null && questions.length === 0)}
          className="overflow-x-auto rounded-2xl border border-zinc-200 bg-white shadow-sm"
        >
          <table className="min-w-full text-left text-sm">
            <thead className="bg-zinc-50 text-zinc-500">
              <tr>
                <th className="px-4 py-3 font-medium">Topic</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">Confidence</th>
                <th className="px-4 py-3 font-medium">Answer</th>
                <th className="px-4 py-3 font-medium">Reviewed</th>
                <th className="px-4 py-3 font-medium">Action</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((question) => (
                <tr key={question.id} className="border-t border-zinc-100">
                  <td className="px-4 py-3">
                    <div className="font-medium text-zinc-900">{question.topic || question.subject || "No topic"}</div>
                    <div className="text-xs text-zinc-400">
                      {question.created_at ? new Date(question.created_at).toLocaleString() : ""}
                    </div>
                  </td>
                  <td className="px-4 py-3 capitalize">{question.status}</td>
                  <td className="px-4 py-3">
                    <ConfidenceBadge flag={question.confidence_flag} status={question.status} />
                  </td>
                  <td className="px-4 py-3 max-w-xs truncate">{question.final_answer || "None yet"}</td>
                  <td className="px-4 py-3">{question.reviewed ? "Yes" : "No"}</td>
                  <td className="px-4 py-3">
                    <div className="flex gap-2">
                      <Link
                        href={`/question/${question.id}`}
                        className="rounded-lg border border-zinc-200 px-2 py-1 text-xs hover:bg-zinc-50"
                      >
                        Open
                      </Link>
                      {!question.reviewed && question.final_answer ? (
                        <button
                          type="button"
                          onClick={() => handleApprove(question.id)}
                          className="rounded-lg bg-indigo-600 px-2 py-1 text-xs text-white hover:bg-indigo-700"
                        >
                          Approve
                        </button>
                      ) : null}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {shown.length === 0 ? (
            <p className="p-6 text-sm text-zinc-500">
              {questions.length === 0 ? "No questions logged yet." : "Everything is reviewed."}
            </p>
          ) : null}
        </div>
      </main>
    </div>
  );
}
