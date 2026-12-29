import type { AdminQuestionSummary, Answer, CheckReport, ClassRoom, ClassSummary, Puzzle, Question, TeachReply } from "./types";

// On Vercel the site and the API share one address, so a production build needs no URL.
const API_URL = process.env.NEXT_PUBLIC_API_URL || (process.env.NODE_ENV === "production" ? "" : "http://localhost:8000");
const LARGEST_UPLOAD = 3_000_000; // Vercel refuses requests over 4.5 MB

function errorMessage(body: string, status: number): string {
  try {
    const detail = JSON.parse(body).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
  } catch {
    // Not JSON: fall through to the general message.
  }
  return "Something went wrong (" + status + "). Please try again.";
}

async function apiFetch<T>(path: string, token: string | null, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token.trim()}`);

  let response: Response;
  try {
    response = await fetch(API_URL + path, { ...options, headers });
  } catch {
    throw new Error("Aditi's server is not answering. It may be waking up, so try again in a minute.");
  }
  if (!response.ok) throw new Error(errorMessage(await response.text(), response.status));
  return response.json() as Promise<T>;
}

export function checkWorking(token: string | null, lines: string[], task: string) {
  return apiFetch<CheckReport>("/api/check", token, { method: "POST", body: JSON.stringify({ lines, task }) });
}

/** Phone photos are often too big to upload. Text stays readable at 2000 pixels. */
async function shrink(file: File): Promise<Blob> {
  if (file.size <= LARGEST_UPLOAD) return file;
  const image = await createImageBitmap(file).catch(() => {
    throw new Error("I could not open this picture. Try a JPG or PNG.");
  });
  const scale = Math.min(1, 2000 / Math.max(image.width, image.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(image.width * scale);
  canvas.height = Math.round(image.height * scale);
  canvas.getContext("2d")!.drawImage(image, 0, 0, canvas.width, canvas.height);
  return new Promise((resolve) => canvas.toBlob((blob) => resolve(blob ?? file), "image/jpeg", 0.85));
}

export async function readWorking(token: string, file: File) {
  const body = new FormData();
  body.append("image", await shrink(file), "photo");
  return apiFetch<{ lines: string[]; confidence: number }>("/api/read-working", token, { method: "POST", body });
}

export function getPuzzle(level: string, avoid: string[]) {
  const query = new URLSearchParams({ level, avoid: avoid.join(",") });
  return apiFetch<Puzzle>("/api/teach?" + query, null);
}

export function answerPuzzle(answer: { id: string; line: number; reason?: string; fix?: string }) {
  return apiFetch<TeachReply>("/api/teach", null, { method: "POST", body: JSON.stringify(answer) });
}

export function getSampleClass() {
  return apiFetch<ClassSummary>("/api/sample-class", null);
}

export function listClasses(token: string) {
  return apiFetch<ClassRoom[]>("/api/classes", token);
}

export function getClass(token: string, id: string) {
  return apiFetch<ClassSummary>("/api/classes/" + id, token);
}

export function createClass(token: string, name: string) {
  return apiFetch<ClassRoom>("/api/classes", token, { method: "POST", body: JSON.stringify({ name }) });
}

export function joinClass(token: string, code: string, displayName: string) {
  return apiFetch<{ name: string }>("/api/classes/join", token, {
    method: "POST",
    body: JSON.stringify({ code, display_name: displayName }),
  });
}

export function askQuestion(token: string | null, question: string, level: string, subject?: string) {
  return apiFetch<Answer>("/api/ask", token, { method: "POST", body: JSON.stringify({ question, level, subject: subject || undefined }) });
}

export async function readQuestion(token: string, file: File, subject?: string) {
  const body = new FormData();
  body.append("image", await shrink(file), "photo");
  if (subject) body.append("subject", subject);
  return apiFetch<{ text: string; confidence: number; needs_diagram: boolean }>("/api/read-question", token, {
    method: "POST",
    body,
  });
}

/** Whether the server has an AI model. Without one it answers typed maths and chemistry only. */
export function getHealth() {
  return apiFetch<{ ai: boolean }>("/health", null);
}

export async function getQuestion(token: string, id: string) {
  return apiFetch<Question>("/api/questions/" + id, token);
}

export async function listQuestions(token: string) {
  return apiFetch<Question[]>("/api/questions", token);
}

export async function listAdminQuestions(token: string) {
  return apiFetch<AdminQuestionSummary[]>("/api/admin/questions", token);
}

export async function markReviewed(
  token: string,
  id: string,
  payload: {
    reviewed?: boolean;
    final_answer?: string;
    explanation?: string;
    confidence_flag?: string;
  }
) {
  return apiFetch<{ ok: boolean }>("/api/admin/questions/" + id + "/review", token, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}
