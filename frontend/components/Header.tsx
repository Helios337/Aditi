"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import { createClient } from "@/lib/supabase/client";

const LINKS = [
  { href: "/check", label: "Check my working" },
  { href: "/teach", label: "Teach Aditi" },
  { href: "/teacher", label: "Teacher view" },
  { href: "/dashboard", label: "Solve a photo" },
];

export function Header({ email }: { email?: string | null }) {
  const router = useRouter();
  const path = usePathname();

  async function signOut() {
    await createClient().auth.signOut();
    router.push("/login");
    router.refresh();
  }

  return (
    <header className="bg-page shadow-sm">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
        <Link href="/" className="font-hand text-2xl font-bold text-pen">
          Aditi
        </Link>
        <nav aria-label="Main" className="order-last flex w-full flex-wrap gap-x-5 gap-y-1 text-sm sm:order-none sm:w-auto">
          {LINKS.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              aria-current={path === link.href ? "page" : undefined}
              className={`py-1 hover:text-pen ${path === link.href ? "font-semibold text-pen underline decoration-2 underline-offset-8" : "text-ink"}`}
            >
              {link.label}
            </Link>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-3 text-sm">
          {email ? (
            <>
              <Link href="/admin" className="text-muted hover:text-pen">
                Review queue
              </Link>
              <button type="button" onClick={signOut} className="cursor-pointer text-muted hover:text-pen">
                Sign out
              </button>
            </>
          ) : (
            <Link href="/login" className="text-muted hover:text-pen">
              Sign in
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
