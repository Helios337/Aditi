"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import { Aditi } from "@/components/Aditi";
import { createClient } from "@/lib/supabase/client";

const LINKS = [
  { href: "/", label: "Ask", short: "Ask", icon: "M9 9 A3.2 3.2 0 1 1 13.4 12 Q12 12.7 12 14.5 M12 18.6 V18.7" },
  { href: "/check", label: "Check my working", short: "Check", icon: "M4 13 L9.5 18.5 L20 6" },
  { href: "/teach", label: "Teach Aditi", short: "Teach", icon: "M4 5 H20 V16 H11 L6.5 20 V16 H4Z" },
  { href: "/dashboard", label: "My questions", short: "Mine", icon: "M5 4 H19 V20 H5Z M9 9 H15 M9 13 H15" },
  { href: "/teacher", label: "Teacher view", short: "Class", icon: "M5 20 V13 M12 20 V5 M19 20 V9" },
];

/** Takes its colours from the field it stands on. On phones the main links sit at the bottom, under the thumb. */
export function Header({ email }: { email?: string | null }) {
  const router = useRouter();
  const path = usePathname();

  async function signOut() {
    await createClient().auth.signOut();
    router.push("/login");
    router.refresh();
  }

  return (
    <>
      <header>
        <div className="mx-auto flex max-w-6xl items-center gap-x-6 px-4 py-3">
          <Link href="/" className="flex items-center gap-2 font-display text-3xl font-bold">
            <Aditi className="h-11 w-11" />
            Aditi
          </Link>
          <nav aria-label="Main" className="hidden gap-x-1 text-[0.95rem] lg:flex">
            {LINKS.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                aria-current={path === link.href ? "page" : undefined}
                className={`rounded-lg px-3 py-2 ${path === link.href ? "bg-ink font-semibold text-white" : "hover:bg-current/10"}`}
              >
                {link.label}
              </Link>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-4 text-[0.95rem]">
            {email ? (
              <>
                <Link href="/admin" className="py-2 underline-offset-4 hover:underline">
                  Review queue
                </Link>
                <button type="button" onClick={signOut} className="cursor-pointer py-2 underline-offset-4 hover:underline">
                  Sign out
                </button>
              </>
            ) : (
              <Link href="/login" className="py-2 underline-offset-4 hover:underline">
                Sign in
              </Link>
            )}
          </div>
        </div>
      </header>
      <nav
        aria-label="Main"
        className="fixed inset-x-0 bottom-0 z-40 grid grid-cols-5 bg-ink pb-[env(safe-area-inset-bottom)] text-white lg:hidden"
      >
        {LINKS.map((link) => (
          <Link
            key={link.href}
            href={link.href}
            aria-current={path === link.href ? "page" : undefined}
            className={`flex min-h-14 flex-col items-center justify-center gap-0.5 text-[0.8rem] ${path === link.href ? "font-semibold text-marigold" : ""}`}
          >
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d={link.icon} />
            </svg>
            {link.short}
          </Link>
        ))}
      </nav>
    </>
  );
}
