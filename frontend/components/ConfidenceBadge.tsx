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

export function ConfidenceBadge({ flag }: { flag: ConfidenceFlag }) {
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[0.85rem] font-medium ${styles[flag]}`}
    >
      {labels[flag]}
    </span>
  );
}
