export type QuestionStatus = "pending" | "processing" | "completed" | "failed";
export type ConfidenceFlag = "verified" | "unverified" | "needs_review";
export type SolverUsed = "sympy" | "wolfram" | "llm_only";

/** The reply to one question. */
export interface Answer {
  question: string;
  level: string;
  subject: string;
  topic: string;
  answer: string | null;
  flag: ConfidenceFlag;
  /** What was checked, and what was not. */
  note: string;
  hints: string[];
  steps: { text: string; why: string }[];
  trap: string | null;
  practice: string | null;
  /** First line and task for "Check my working". */
  work: { line: string; task: string } | null;
  used_ai: boolean;
  /** What stands behind a "verified" answer. Missing on answers saved before this was added. */
  checked_by?: "calculation" | "web" | null;
  sources?: { url: string; title: string }[];
}

export interface Question {
  id: string;
  status: QuestionStatus;
  image_url?: string | null;
  ocr_text?: string | null;
  ocr_confidence?: number | null;
  subject?: string | null;
  topic?: string | null;
  question_type?: string | null;
  solver_used?: SolverUsed | null;
  verified: boolean;
  confidence_flag: ConfidenceFlag;
  final_answer?: string | null;
  explanation?: string | null;
  error_message?: string | null;
  level?: string | null;
  answer?: Answer | null;
  reviewed: boolean;
  reviewed_at?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  can_review?: boolean;
}

export interface AdminQuestionSummary {
  id: string;
  status: QuestionStatus;
  student_id?: string | null;
  subject?: string | null;
  topic?: string | null;
  confidence_flag: ConfidenceFlag;
  verified: boolean;
  reviewed: boolean;
  final_answer?: string | null;
  created_at?: string | null;
}

export type StepStatus = "start" | "ok" | "warn" | "wrong" | "wrong_again" | "follows" | "unchecked" | "unreadable";

export interface Step {
  n: number;
  text: string;
  status: StepStatus;
  note: string;
}

export interface CheckReport {
  steps: Step[];
  task: string;
  verdict: "correct" | "wrong" | "unclear";
  first_wrong: number | null;
  witness: string | null;
  finished: boolean;
  missing_constant: boolean;
  misconception: { id: string; name: string; topic: string; idea: string; hint: string } | null;
  practice: { title: string; question: string } | null;
}

export interface Puzzle {
  id: string;
  level: string;
  title: string;
  lines: string[];
  says: string;
}

export interface TeachReply {
  stage: "line" | "reason" | "fix";
  correct: boolean;
  message: string;
  reasons?: { id: string; text: string }[];
  learned?: string | null;
}

export interface ClassRoom {
  id: string;
  name: string;
  join_code: string;
}

export interface ClassSummary {
  name: string;
  sample: boolean;
  join_code?: string;
  attempts: number;
  correct: number;
  students: { name: string; attempts: number; correct: number; focus: string | null; repeats: number }[];
  misconceptions: {
    id: string;
    name: string;
    topic: string;
    idea: string;
    hint: string;
    students: number;
    times: number;
    who: string[];
    example: { lines: string[]; wrong_line: number | null };
  }[];
  starter: { misconception: string; title: string; lines: string[]; wrong_line: number; ask: string } | null;
}
