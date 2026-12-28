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
    <form onSubmit={handleSubmit} className="sheet p-6">
      <h2 className="text-2xl">Upload a question</h2>
      <p className="mt-2 text-muted">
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
        {error ? <p className="text-red-pen">{error}</p> : null}
        <button
          type="submit"
          disabled={!file || loading}
          className="key self-start"
        >
          {loading ? "Uploading…" : "Submit question"}
        </button>
      </div>
    </form>
  );
}
