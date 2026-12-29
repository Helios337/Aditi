"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { Header } from "@/components/Header";
import { JoinClass } from "@/components/JoinClass";
import { MyClass } from "@/components/MyClass";
import { QuestionCard } from "@/components/QuestionCard";
import { listQuestions } from "@/lib/api";
import { accountLevel } from "@/lib/levels";
import { createClient } from "@/lib/supabase/client";
import type { Question } from "@/lib/types";

export default function DashboardPage() {
  const router = useRouter();
  const [token, setToken] = useState<string | null>(null);
  const [email, setEmail] = useState<string | null>(null);
  const [level, setLevel] = useState<string | null>(null);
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
      setLevel(accountLevel(session.user.user_metadata.level));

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
        <section className="space-y-3">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-4">
            <h1 className="text-4xl">My questions</h1>
            <Link href="/" className="key">
              Ask a question
            </Link>
          </div>
          {questions.length === 0 ? (
            <p className="sheet p-6">Nothing here yet. Questions you ask while signed in are kept on this page.</p>
          ) : (
            questions.map((question) => <QuestionCard key={question.id} question={question} />)
          )}
        </section>
        <div>
          <MyClass saved={level} />
          <JoinClass token={token} />
        </div>
      </main>
    </div>
  );
}
