"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { ConfidenceBadge } from "@/components/ConfidenceBadge";
import { Header } from "@/components/Header";
import { listAdminQuestions, markReviewed } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import type { AdminQuestionSummary } from "@/lib/types";

export default function AdminPage() {
  const router = useRouter();
  const [email, setEmail] = useState<string | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [questions, setQuestions] = useState<AdminQuestionSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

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

  async function handleMarkReviewed(id: string) {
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
      setError(err instanceof Error ? err.message : "Failed to mark question reviewed");
    }
  }

  return (
    <div className="field field-marigold min-h-dvh pb-24">
      <Header email={email} />
      <main className="mx-auto max-w-6xl px-4 py-8">
        <div className="mb-6">
          <h1 className="text-4xl">Review queue</h1>
          <p className="mt-2 text-lg">
            Manually review flagged answers. Set your email in backend `ADMIN_EMAILS`.
          </p>
        </div>

        {loading ? <p className="text-lg">Loading…</p> : null}
        {error ? <p className="sheet mb-4 p-4 text-red-pen">{error}</p> : null}

        <div className="sheet overflow-x-auto">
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
              {questions.map((question) => (
                <tr key={question.id} className="border-t border-rule">
                  <td className="px-4 py-3">
                    <div className="font-medium text-ink">{question.topic || question.subject || "—"}</div>
                    <div className="text-xs text-muted">
                      {question.created_at ? new Date(question.created_at).toLocaleString() : ""}
                    </div>
                  </td>
                  <td className="px-4 py-3 capitalize">{question.status}</td>
                  <td className="px-4 py-3">
                    <ConfidenceBadge flag={question.confidence_flag} />
                  </td>
                  <td className="px-4 py-3 max-w-xs truncate">{question.final_answer || "—"}</td>
                  <td className="px-4 py-3">{question.reviewed ? "Yes" : "No"}</td>
                  <td className="px-4 py-3">
                    <div className="flex gap-2">
                      <a
                        href={`/question/${question.id}`}
                        className="key key-white key-small"
                      >
                        Open
                      </a>
                      {!question.reviewed ? (
                        <button
                          type="button"
                          onClick={() => handleMarkReviewed(question.id)}
                          className="key key-small"
                        >
                          Mark reviewed
                        </button>
                      ) : null}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {questions.length === 0 && !loading ? (
            <p className="p-6 text-sm text-muted">No questions logged yet.</p>
          ) : null}
        </div>
      </main>
    </div>
  );
}
