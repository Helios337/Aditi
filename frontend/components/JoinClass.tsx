"use client";

import { useState } from "react";

import { joinClass } from "@/lib/api";

export function JoinClass({ token }: { token: string }) {
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [message, setMessage] = useState<string | null>(null);

  async function join(event: React.FormEvent) {
    event.preventDefault();
    try {
      const room = await joinClass(token, code, name);
      setMessage(`You joined ${room.name}.`);
      setCode("");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not join the class.");
    }
  }

  return (
    <form onSubmit={join} className="sheet p-6">
      <h2 className="text-2xl">Join a class</h2>
      <p className="mt-2 text-muted">
        Your teacher will see the name you type here and the working you check after joining.
      </p>
      <div className="mt-4 flex flex-wrap items-end gap-3">
        <label className="text-sm text-muted">
          Class code
          <input required minLength={4} maxLength={12} value={code} onChange={(e) => setCode(e.target.value)}
            className="mt-1 block w-36 h-11 rounded-xl border border-rule px-3 text-base uppercase" />
        </label>
        <label className="text-sm text-muted">
          Your name in class
          <input required maxLength={40} value={name} onChange={(e) => setName(e.target.value)}
            className="mt-1 block w-44 h-11 rounded-xl border border-rule px-3 text-base" />
        </label>
        <button type="submit" className="key">
          Join
        </button>
      </div>
      {message ? <p role="status" className="mt-3 text-sm">{message}</p> : null}
    </form>
  );
}
