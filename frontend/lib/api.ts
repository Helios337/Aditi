import type { AdminQuestionSummary, ConfidenceFlag, Question } from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/** The API explains an error as {"detail": "..."}. Return only the sentence. */
async function errorDetail(response: Response): Promise<string> {
  const text = await response.text();
  try {
    const { detail } = JSON.parse(text);
    return typeof detail === "string" ? detail : "";
  } catch {
    return text;
  }
}

async function apiFetch<T>(
  path: string,
  token: string,
  options: RequestInit = {}
): Promise<T> {
  const response = await fetch(API_URL + path, {
    ...options,
    headers: {
      ...(options.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      Authorization: `Bearer ${token.trim()}`,
      ...(options.headers as Record<string, string>),
    },
  });

  if (!response.ok) {
    throw new Error((await errorDetail(response)) || "Request failed (" + response.status + ")");
  }

  return response.json() as Promise<T>;
}

export async function uploadQuestion(token: string, file: File) {
  const formData = new FormData();
  formData.append("image", file);
  return apiFetch<{ id: string; status: string }>("/api/questions", token, {
    method: "POST",
    body: formData,
  });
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

export async function reviewQuestion(
  token: string,
  id: string,
  payload: {
    confidence_flag: ConfidenceFlag;
    final_answer?: string;
    explanation?: string;
  }
) {
  return apiFetch<{ ok: boolean }>("/api/admin/questions/" + id + "/review", token, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}
