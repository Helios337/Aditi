"use client";

import { useEffect, useState } from "react";

import { accountLevel } from "@/lib/levels";
import { createClient } from "@/lib/supabase/client";

/** The signed-in user, or nulls. Public pages also work when Supabase is not set up. */
export function useToken() {
  const [session, setSession] = useState<{ token: string | null; email: string | null; level: string | null; ready: boolean }>({
    token: null,
    email: null,
    level: null,
    ready: !process.env.NEXT_PUBLIC_SUPABASE_URL,
  });

  useEffect(() => {
    if (!process.env.NEXT_PUBLIC_SUPABASE_URL) return;
    let active = true;
    createClient()
      .auth.getSession()
      .then(({ data }) => {
        if (!active) return;
        const user = data.session?.user;
        setSession({
          token: data.session?.access_token ?? null,
          email: user?.email ?? null,
          level: accountLevel(user?.user_metadata.level),
          ready: true,
        });
      })
      .catch(() => active && setSession({ token: null, email: null, level: null, ready: true }));
    return () => {
      active = false;
    };
  }, []);

  return session;
}
