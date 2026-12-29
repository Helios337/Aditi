import type { ConfidenceFlag } from "@/lib/types";

const styles: Record<ConfidenceFlag, string> = {
  verified: "bg-emerald-100 text-emerald-800 border-emerald-200",
  unverified: "bg-amber-100 text-amber-800 border-amber-200",
  needs_review: "bg-rose-100 text-rose-800 border-rose-200",
};

const labels: Record<ConfidenceFlag, string> = {
  verified: "Calculation checked",
  unverified: "AI answer, not checked",
  needs_review: "Do not rely on this yet",
};

export function ConfidenceBadge({ flag, reviewed = false }: { flag: ConfidenceFlag; reviewed?: boolean }) {
  return (
    <span
      className={`inline-flex shrink-0 items-center whitespace-nowrap rounded-full border px-2.5 py-0.5 text-[0.85rem] font-medium ${styles[flag]}`}
    >
      {reviewed && flag === "verified" ? "Checked by a person" : labels[flag]}
    </span>
  );
}
