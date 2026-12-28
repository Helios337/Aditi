"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { Header } from "@/components/Header";
import { JoinClass } from "@/components/JoinClass";
import { QuestionCard } from "@/components/QuestionCard";
import { QuestionUpload } from "@/components/QuestionUpload";
import { listQuestions } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import type { Question } from "@/lib/types";

export default function DashboardPage() {
  const router = useRouter();
  const [token, setToken] = useState<string | null>(null);
  const [email, setEmail] = useState<string | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refreshQuestions = useCallback(async (accessToken: string) => {
    const data = await listQuestions(accessToken);
    setQuestions(data);
    setError(null);
  }, []);

  useEffect(() => {
    async function init() {
      const supabase = createClient();
      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session) {
        router.push("/login");
        return;
      }

      setToken(session.access_token);
      setEmail(session.user.email ?? null);

      try {
        await refreshQuestions(session.access_token);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load questions");
      } finally {
        setLoading(false);
      }
    }

    init();
  }, [router, refreshQuestions]);

  if (loading || !token) {
    return (
      <div className="field field-marigold flex min-h-dvh items-center justify-center">
        <p className="text-lg">Loading...</p>
      </div>
    );
  }

  return (
    <div className="field field-marigold min-h-dvh pb-24">
      <Header email={email} />
      <main className="mx-auto grid max-w-6xl gap-8 px-4 py-8 lg:grid-cols-[1.1fr_0.9fr]">
        {error ? (
          <div className="lg:col-span-2 sheet p-4 text-red-pen">
            {error}
          </div>
        ) : null}
        <div className="space-y-6">
          <QuestionUpload
            token={token}
            onUploaded={(id) => {
              refreshQuestions(token);
              router.push(`/question/${id}`);
            }}
          />
          <JoinClass token={token} />
        </div>
        <section className="space-y-3">
          <h2 className="text-2xl">Recent questions</h2>
          {questions.length === 0 ? (
            <p className="sheet p-6">
              No questions yet. Upload your first doubt to get started.
            </p>
          ) : (
            questions.map((question) => <QuestionCard key={question.id} question={question} />)
          )}
        </section>
      </main>
    </div>
  );
}
