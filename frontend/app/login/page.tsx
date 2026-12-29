"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { Aditi } from "@/components/Aditi";
import { Header } from "@/components/Header";
import { createClient } from "@/lib/supabase/client";
import { LEVELS } from "@/lib/levels";

const ACCOUNTS_READY = Boolean(process.env.NEXT_PUBLIC_SUPABASE_URL && process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY);
const DEMO_MODE = process.env.NEXT_PUBLIC_DEMO_MODE === "true";

// Anything NEXT_PUBLIC_ is readable by every visitor, so only the student account can be offered here.
const DEMO_STUDENT_PASSWORD = process.env.NEXT_PUBLIC_DEMO_STUDENT_PASSWORD ?? "";

const DEMO_ACCOUNTS = DEMO_STUDENT_PASSWORD
  ? [{ label: "Student demo", email: "demo@aditi.dev", password: DEMO_STUDENT_PASSWORD }]
  : [];

export default function LoginPage() {
  return (
    <div className="field field-cobalt min-h-dvh pb-24">
      <Header />
      {ACCOUNTS_READY ? (
        <LoginForm />
      ) : (
        <main className="mx-auto w-full max-w-[42rem] px-4 py-12">
          <Aditi mood="thinking" className="mb-4 w-44" />
          <h1 className="text-4xl sm:text-5xl">Accounts are not set up here</h1>
          <p className="mt-3 text-lg">
            This copy of Aditi runs without a database, so it cannot keep your questions. You can still ask them, check
            your working, teach Aditi and open the sample class.
          </p>
          <Link href="/" className="key key-marigold mt-6">
            Ask a question
          </Link>
        </main>
      )}
    </div>
  );
}

function LoginForm() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [level, setLevel] = useState("");
  const [isSignUp, setIsSignUp] = useState(false);
  const [loading, setLoading] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [messageType, setMessageType] = useState<"error" | "success">("error");

  async function handleForgotPassword() {
    if (!email.trim()) {
      setMessageType("error");
      setMessage("Enter your email above, then click Forgot password.");
      return;
    }

    setResetting(true);
    setMessage(null);

    const supabase = createClient();
    const { error } = await supabase.auth.resetPasswordForEmail(email.trim(), {
      redirectTo: `${window.location.origin}/login`,
    });

    setResetting(false);

    if (error) {
      setMessageType("error");
      setMessage(error.message);
      return;
    }

    setMessageType("success");
    setMessage("Password reset email sent. Check your inbox and spam folder.");
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    setMessage(null);

    const supabase = createClient();

    if (isSignUp) {
      const { data, error } = await supabase.auth.signUp({
        email,
        password,
        options: {
          emailRedirectTo: `${window.location.origin}/dashboard`,
          data: { level },
        },
      });
      setLoading(false);

      if (error) {
        setMessageType("error");
        setMessage(error.message);
        return;
      }

      if (!data.session) {
        setMessageType("success");
        setMessage(
          "Account created! Check your email for a confirmation link, then sign in here."
        );
        setIsSignUp(false);
        return;
      }

      router.push("/dashboard");
      router.refresh();
      return;
    }

    try {
      const { data, error } = await supabase.auth.signInWithPassword({ email, password });

      if (error) {
        setMessageType("error");
        setMessage(error.message);
        return;
      }

      if (!data.session) {
        setMessageType("error");
        setMessage("Sign in failed. Confirm your email first, then try again.");
        return;
      }

      window.location.assign("/dashboard");
    } catch (err) {
      setMessageType("error");
      setMessage(err instanceof Error ? err.message : "Sign in failed. Check your connection.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex items-center justify-center px-4 py-12">
      <div className="sheet w-full max-w-md p-8">
        <div className="mb-6 text-center">
          <Aditi className="mx-auto w-28" />
          <h1 className="mt-2 text-3xl">{isSignUp ? "Create your account" : "Welcome back"}</h1>
          <p className="mt-2 text-muted">Sign in to photograph your work, solve photo questions and join a class</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="email" className="mb-1 block text-sm font-medium text-ink">
              Email
            </label>
            <input
              id="email"
              type="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className="w-full rounded-xl border border-rule bg-white h-11 px-3 text-ink placeholder:text-muted outline-none ring-pen focus:ring-2"
            />
          </div>
          <div>
            <div className="mb-1 flex items-center justify-between">
              <label htmlFor="password" className="block text-sm font-medium text-ink">
                Password
              </label>
              {!isSignUp ? (
                <button
                  type="button"
                  onClick={handleForgotPassword}
                  disabled={resetting}
                  className="text-xs font-medium text-pen hover:underline disabled:opacity-50"
                >
                  {resetting ? "Sending…" : "Forgot password?"}
                </button>
              ) : null}
            </div>
            <input
              id="password"
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="w-full rounded-xl border border-rule bg-white h-11 px-3 text-ink placeholder:text-muted outline-none ring-pen focus:ring-2"
            />
          </div>

          {isSignUp ? (
            <div>
              <label htmlFor="level" className="mb-1 block text-sm font-medium text-ink">
                Which class are you in?
              </label>
              <select
                id="level"
                required
                value={level}
                onChange={(event) => setLevel(event.target.value)}
                className="h-11 w-full rounded-xl border border-rule bg-white px-3 text-ink outline-none ring-pen focus:ring-2"
              >
                <option value="" disabled>
                  Choose your class
                </option>
                {LEVELS.filter((option) => option.value !== "auto").map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
                <option value="auto">I am a teacher or parent</option>
              </select>
              <p className="mt-1 text-sm text-muted">You are asked only once. You can change it later in My questions.</p>
            </div>
          ) : null}

          {message ? (
            <p
              className={`text-sm ${
                messageType === "success" ? "text-tick" : "text-red-pen"
              }`}
            >
              {message}
            </p>
          ) : null}

          <button
            type="submit"
            disabled={loading}
            className="key w-full"
          >
            {loading ? "Please wait…" : isSignUp ? "Create account" : "Sign in"}
          </button>
        </form>

        <button
          type="button"
          onClick={() => setIsSignUp((value) => !value)}
          className="mt-4 w-full text-sm text-pen hover:underline"
        >
          {isSignUp ? "Already have an account? Sign in" : "Need an account? Sign up"}
        </button>

        {DEMO_MODE && DEMO_ACCOUNTS.length > 0 ? (
          <div className="mt-6 rounded-xl border border-rule bg-desk p-4">
            <p className="text-sm font-medium text-ink">Demo account</p>
            <p className="mt-1 text-xs text-pen">
              Click to fill credentials, then sign in.
            </p>
            <div className="mt-3 space-y-2">
              {DEMO_ACCOUNTS.map((account) => (
                <button
                  key={account.email}
                  type="button"
                  onClick={() => {
                    setIsSignUp(false);
                    setEmail(account.email);
                    setPassword(account.password);
                    setMessage(null);
                  }}
                  className="w-full rounded-lg border border-rule bg-white px-3 py-2 text-left text-xs text-ink hover:bg-desk"
                >
                  <span className="font-medium">{account.label}</span>
                  <span className="mt-0.5 block text-pen">
                    {account.email} / {account.password}
                  </span>
                </button>
              ))}
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
}
