-- ADITI schema (Supabase Postgres)
-- Run in Supabase SQL Editor after creating your project. Safe to run again after an update.
--
-- If `vector` extension fails here, enable it first in Supabase Dashboard:
-- Database → Extensions → search "vector" → Enable

CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

CREATE TABLE IF NOT EXISTS questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    image_url TEXT,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    ocr_text TEXT,
    ocr_confidence DOUBLE PRECISION,
    subject TEXT,
    topic TEXT,
    question_type TEXT,
    retrieval_match_id UUID,
    solver_used TEXT CHECK (solver_used IN ('sympy', 'wolfram', 'llm_only')),
    verified BOOLEAN DEFAULT FALSE,
    confidence_flag TEXT DEFAULT 'needs_review'
        CHECK (confidence_flag IN ('verified', 'unverified', 'needs_review')),
    final_answer TEXT,
    explanation TEXT,
    error_message TEXT,
    reviewed BOOLEAN DEFAULT FALSE,
    reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

-- Ask a question: the student's class, and the full answer with hints and steps.
ALTER TABLE questions ADD COLUMN IF NOT EXISTS level TEXT;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS answer JSONB;

CREATE TABLE IF NOT EXISTS corpus_solutions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source TEXT,
    question_text TEXT NOT NULL,
    solution_text TEXT,
    official_answer TEXT,
    embedding VECTOR(768)
);

CREATE TABLE IF NOT EXISTS feedback (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    question_id UUID REFERENCES questions(id) ON DELETE CASCADE,
    student_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    reported_issue TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_questions_student_id ON questions(student_id);
CREATE INDEX IF NOT EXISTS idx_questions_status ON questions(status);
CREATE INDEX IF NOT EXISTS idx_questions_confidence_flag ON questions(confidence_flag);
CREATE INDEX IF NOT EXISTS idx_questions_created_at ON questions(created_at DESC);

ALTER TABLE questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE corpus_solutions ENABLE ROW LEVEL SECURITY;  -- no policies: only the backend can use it

DROP POLICY IF EXISTS "Students can view own questions" ON questions;
CREATE POLICY "Students can view own questions"
    ON questions FOR SELECT
    USING (auth.uid() = student_id);

DROP POLICY IF EXISTS "Students can insert own questions" ON questions;
CREATE POLICY "Students can insert own questions"
    ON questions FOR INSERT
    WITH CHECK (auth.uid() = student_id);

DROP POLICY IF EXISTS "Students can view own feedback" ON feedback;
CREATE POLICY "Students can view own feedback"
    ON feedback FOR SELECT
    USING (auth.uid() = student_id);

DROP POLICY IF EXISTS "Students can insert feedback on own questions" ON feedback;
CREATE POLICY "Students can insert feedback on own questions"
    ON feedback FOR INSERT
    WITH CHECK (
        auth.uid() = student_id
        AND EXISTS (
            SELECT 1 FROM questions q
            WHERE q.id = question_id AND q.student_id = auth.uid()
        )
    );

-- Check my working, and the teacher view.
-- These tables have row level security on and no policies, so only the backend can read them.
CREATE TABLE IF NOT EXISTS classes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    teacher_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    join_code TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS class_members (
    class_id UUID NOT NULL REFERENCES classes(id) ON DELETE CASCADE,
    student_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    display_name TEXT NOT NULL,
    joined_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (class_id, student_id)
);

CREATE TABLE IF NOT EXISTS attempts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    lines JSONB NOT NULL,
    task TEXT NOT NULL,
    verdict TEXT NOT NULL CHECK (verdict IN ('correct', 'wrong', 'unclear')),
    first_wrong INTEGER,
    misconception TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_classes_teacher_id ON classes(teacher_id);
CREATE INDEX IF NOT EXISTS idx_attempts_student_created ON attempts(student_id, created_at DESC);

ALTER TABLE classes ENABLE ROW LEVEL SECURITY;
ALTER TABLE class_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE attempts ENABLE ROW LEVEL SECURITY;

GRANT ALL ON ALL TABLES IN SCHEMA public TO service_role;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO service_role;

-- Photos are read and then dropped, so new projects need no storage bucket.
-- Older projects keep the private bucket question-images for questions asked before this change.
