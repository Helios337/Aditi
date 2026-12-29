"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { ConfidenceBadge } from "@/components/ConfidenceBadge";
import { Header } from "@/components/Header";
import { listAdminQuestions, markReviewed } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import type { AdminQuestionSummary } from "@/lib/types";

/** Answers that nobody and nothing has checked yet. */
function isOpen(question: AdminQuestionSummary) {
  return !question.reviewed && question.confidence_flag !== "verified";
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
      await markReviewed(token, id, { reviewed: true, confidence_flag: "verified" });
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
    <div className="field field-marigold min-h-dvh pb-24">
      <Header email={email} />
      <main className="mx-auto max-w-6xl px-4 py-8">
        <div className="mb-6">
          <h1 className="text-4xl">Review queue</h1>
          <p className="mt-2 text-lg">
            Open a question to correct its answer, approve it or hold it back.
          </p>
        </div>

        {loading ? <p className="text-lg">Loading…</p> : null}
        {error ? <p role="alert" className="sheet mb-4 p-4 text-red-pen">{error}</p> : null}

        {questions.length > 0 ? (
          <div className="mb-4 flex gap-3" role="group" aria-label="Show">
            {[
              { all: false, label: `To review (${open.length})` },
              { all: true, label: `All (${questions.length})` },
            ].map(({ all, label }) => (
              <button
                key={label}
                type="button"
                aria-pressed={showAll === all}
                onClick={() => setShowAll(all)}
                className={`key key-small ${showAll === all ? "" : "key-white"}`}
              >
                {label}
              </button>
            ))}
          </div>
        ) : null}

        <div hidden={loading || (error !== null && questions.length === 0)} className="sheet overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-desk text-muted">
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
                <tr key={question.id} className="border-t border-rule">
                  <td className="px-4 py-3">
                    <div className="font-medium text-ink">{question.topic || question.subject || "No topic"}</div>
                    <div className="text-xs text-muted">
                      {question.created_at ? new Date(question.created_at).toLocaleString() : ""}
                    </div>
                  </td>
                  <td className="px-4 py-3 capitalize">{question.status}</td>
                  <td className="px-4 py-3">
                    <ConfidenceBadge flag={question.confidence_flag} reviewed={question.reviewed} web={!question.verified} />
                  </td>
                  <td className="px-4 py-3 max-w-xs truncate">{question.final_answer || "None yet"}</td>
                  <td className="px-4 py-3">{question.reviewed ? "Yes" : "No"}</td>
                  <td className="px-4 py-3">
                    <div className="flex gap-2">
                      <Link
                        href={`/question/${question.id}`}
                        className="key key-white key-small"
                      >
                        Open
                      </Link>
                      {!question.reviewed && question.final_answer ? (
                        <button
                          type="button"
                          onClick={() => handleApprove(question.id)}
                          className="key key-small"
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
            <p className="p-6 text-muted">
              {questions.length === 0 ? "No questions logged yet." : "Everything is reviewed."}
            </p>
          ) : null}
        </div>
      </main>
    </div>
  );
}
