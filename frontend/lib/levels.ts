export const LEVELS = [
  { value: "auto", label: "Not sure" },
  { value: "kg", label: "KG" },
  ...Array.from({ length: 12 }, (_, n) => ({ value: String(n + 1), label: `Class ${n + 1}` })),
  { value: "jee", label: "JEE" },
  { value: "neet", label: "NEET" },
];

export const SUBJECTS = [
  { value: "maths", label: "Maths" },
  { value: "physics", label: "Physics" },
  { value: "chemistry", label: "Chemistry" },
  { value: "biology", label: "Biology" },
  { value: "science", label: "Science" },
  { value: "english", label: "English" },
  { value: "hindi", label: "Hindi" },
  { value: "social science", label: "Social science" },
  { value: "computer science", label: "Computer science" },
  { value: "other", label: "Something else" },
];

/** The class saved with the account, or null. It is checked, because it comes from outside this code. */
export function accountLevel(value: unknown): string | null {
  return LEVELS.find((option) => option.value === value)?.value ?? null;
}
