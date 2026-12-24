import { isWorking, type ConfidenceFlag, type QuestionStatus } from "@/lib/types";

const styles: Record<ConfidenceFlag, string> = {
  verified: "bg-emerald-100 text-emerald-800 border-emerald-200",
  unverified: "bg-amber-100 text-amber-800 border-amber-200",
  needs_review: "bg-rose-100 text-rose-800 border-rose-200",
};

const labels: Record<ConfidenceFlag, string> = {
  verified: "Verified",
  unverified: "AI-generated, not verified",
  needs_review: "Needs review",
};

export function ConfidenceBadge({ flag, status }: { flag: ConfidenceFlag; status: QuestionStatus }) {
  // Every question starts as "needs_review" in the database, so the flag says nothing yet.
  const working = isWorking(status);
  const style = working ? "bg-zinc-100 text-zinc-700 border-zinc-200" : styles[flag];
  return (
    <span
      className={`inline-flex shrink-0 items-center whitespace-nowrap rounded-full border px-2.5 py-0.5 text-xs font-medium ${style}`}
    >
      {working ? "Working on it" : labels[flag]}
    </span>
  );
}
