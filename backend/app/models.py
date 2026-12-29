from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


QuestionStatus = Literal["pending", "processing", "completed", "failed"]
ConfidenceFlag = Literal["verified", "unverified", "needs_review"]
SolverUsed = Literal["sympy", "wolfram", "llm_only"]


Level = Literal["auto", "kg", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "jee", "neet"]
Subject = Literal["maths", "physics", "chemistry", "biology", "science", "english", "hindi", "social science",
                  "computer science", "other"]


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=3000)
    level: Level = "auto"
    subject: Subject | None = None


class QuestionResponse(BaseModel):
    id: UUID
    status: QuestionStatus
    image_url: str | None = None
    ocr_text: str | None = None
    ocr_confidence: float | None = None
    subject: str | None = None
    topic: str | None = None
    question_type: str | None = None
    solver_used: SolverUsed | None = None
    verified: bool = False
    confidence_flag: ConfidenceFlag = "needs_review"
    final_answer: str | None = None
    explanation: str | None = None
    error_message: str | None = None
    reviewed: bool = False
    reviewed_at: datetime | None = None
    level: str | None = None
    answer: dict | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    can_review: bool = Field(default=False, description="True when the person asking is an admin")


class AdminQuestionSummary(BaseModel):
    id: UUID
    status: QuestionStatus
    student_id: UUID | None = None
    subject: str | None = None
    topic: str | None = None
    confidence_flag: ConfidenceFlag
    verified: bool
    reviewed: bool
    final_answer: str | None = None
    created_at: datetime | None = None


class ReviewUpdate(BaseModel):
    reviewed: bool = True
    final_answer: str | None = Field(default=None, max_length=1000)
    explanation: str | None = Field(default=None, max_length=20_000)
    confidence_flag: ConfidenceFlag | None = None


class ProblemModel(BaseModel):
    """A question as the text model understood it, with a plan for the solver."""

    subject: str = "maths"
    topic: str = "unknown"
    question_type: str = "other"
    plan: list[dict] = Field(default_factory=list, description="Steps for app.mathcore.plan.run_plan")
    options: dict[str, str] = Field(default_factory=dict, description="Multiple-choice options by letter")
    llm_answer: str | None = Field(default=None, description="The model's own answer, used as a cross-check")
    needs_review_reason: str | None = None


class SolveResult(BaseModel):
    solver_used: SolverUsed
    verified: bool
    confidence_flag: ConfidenceFlag
    final_answer: str | None
    solve_steps: list[str] = Field(default_factory=list)
    verification_notes: str | None = None
    plan_error: str | None = None


class CheckRequest(BaseModel):
    lines: list[str] = Field(min_length=2, max_length=20)
    task: Literal["auto", "solve", "simplify", "differentiate", "integrate"] = "auto"


class TeachAnswer(BaseModel):
    id: str = Field(max_length=60)
    line: int = Field(ge=1, le=20)
    reason: str | None = Field(default=None, max_length=60)
    fix: str | None = Field(default=None, max_length=400)


class ClassCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class ClassJoin(BaseModel):
    code: str = Field(min_length=4, max_length=12)
    display_name: str = Field(min_length=1, max_length=40)
