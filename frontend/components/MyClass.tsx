"use client";

import { useState } from "react";

import { LEVELS } from "@/lib/levels";
import { createClient } from "@/lib/supabase/client";

/** Change the class that was chosen at sign-up. */
export function MyClass({ saved }: { saved: string | null }) {
  const [level, setLevel] = useState(saved ?? "");
  const [message, setMessage] = useState("Aditi explains every answer for this class.");

  async function change(next: string) {
    const before = level;
    setLevel(next);
    setMessage("Saving…");
    const { error } = await createClient().auth.updateUser({ data: { level: next } });
    if (error) setLevel(before);
    setMessage(error ? "Could not save your class. Please try again." : "Saved.");
  }

  return (
    <section className="sheet mb-8 p-6">
      <label htmlFor="my-class" className="font-display text-2xl font-bold">
        My class
      </label>
      <select
        id="my-class"
        value={level}
        onChange={(event) => change(event.target.value)}
        className="mt-3 block h-11 w-full max-w-xs rounded-xl border border-rule px-3"
      >
        <option value="" disabled>
          Choose your class
        </option>
        {LEVELS.map((option) => (
          <option key={option.value} value={option.value}>
            {option.value === "auto" ? "I am a teacher or parent" : option.label}
          </option>
        ))}
      </select>
      <p role="status" className="mt-2 text-sm text-muted">
        {message}
      </p>
    </section>
  );
}
