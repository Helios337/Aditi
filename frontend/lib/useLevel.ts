"use client";

import { useSyncExternalStore } from "react";

export const LEVELS = [
  { value: "auto", label: "Not sure" },
  { value: "kg", label: "KG" },
  ...Array.from({ length: 12 }, (_, n) => ({ value: String(n + 1), label: `Class ${n + 1}` })),
  { value: "jee", label: "JEE" },
  { value: "neet", label: "NEET" },
];

const KEY = "aditi-level";
const listeners = new Set<() => void>();
let current: string | null = null;

function read(): string {
  if (current === null) {
    try {
      const saved = localStorage.getItem(KEY);
      current = LEVELS.some((level) => level.value === saved) ? saved! : "auto";
    } catch {
      current = "auto"; // storage can be blocked
    }
  }
  return current;
}

function save(level: string) {
  current = level;
  try {
    localStorage.setItem(KEY, level);
  } catch {
    // The choice still holds until the page is closed.
  }
  listeners.forEach((listener) => listener());
}

/** The student's class, remembered on this device. */
export function useLevel(): [string, (level: string) => void] {
  const level = useSyncExternalStore(
    (listener) => {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    read,
    () => "auto"
  );
  return [level, save];
}
