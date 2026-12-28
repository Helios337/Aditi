"use client";

import { useState } from "react";

import { uploadQuestion } from "@/lib/api";

export function QuestionUpload({
  token,
  onUploaded,
}: {
  token: string;
  onUploaded: (id: string) => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function handleFileChange(selected: File | null) {
    setFile(selected);
    setError(null);
    if (preview) URL.revokeObjectURL(preview);
    setPreview(selected ? URL.createObjectURL(selected) : null);
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!file) return;

    setLoading(true);
    setError(null);
    try {
      const result = await uploadQuestion(token, file);
      onUploaded(result.id);
      handleFileChange(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="rounded-2xl border border-rule bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-ink">Upload a question</h2>
      <p className="mt-1 text-sm text-muted">
        Photograph a JEE maths question. Aditi reads it, solves it, checks the calculation a second way and explains it.
      </p>

      <div className="mt-5 flex flex-col gap-4">
        <input
          type="file"
          accept="image/*"
          onChange={(event) => handleFileChange(event.target.files?.[0] ?? null)}
          className="block w-full text-sm text-muted file:mr-4 file:rounded-lg file:border-0 file:bg-desk file:px-4 file:py-2 file:text-sm file:font-medium file:text-pen hover:file:bg-rule"
        />
        {preview ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={preview} alt="Preview" className="max-h-64 rounded-xl border border-rule object-contain" />
        ) : null}
        {error ? <p className="text-sm text-rose-600">{error}</p> : null}
        <button
          type="submit"
          disabled={!file || loading}
          className="inline-flex items-center justify-center rounded-xl bg-pen px-4 py-2.5 text-sm font-medium text-white hover:bg-ink disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loading ? "Uploading..." : "Submit question"}
        </button>
      </div>
    </form>
  );
}
