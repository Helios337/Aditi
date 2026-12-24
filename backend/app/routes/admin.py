from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.auth import AuthUser, require_admin, utc_now_iso
from app.models import AdminQuestionSummary, ReviewUpdate
from app.services.supabase_client import get_supabase

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/questions", response_model=list[AdminQuestionSummary])
async def list_all_questions(
    _: Annotated[AuthUser, Depends(require_admin)],
) -> list[AdminQuestionSummary]:
    supabase = get_supabase()
    result = (
        supabase.table("questions")
        .select(
            "id, status, student_id, subject, topic, confidence_flag, verified, reviewed, final_answer, created_at"
        )
        .order("created_at", desc=True)
        .limit(200)
        .execute()
    )
    return [
        AdminQuestionSummary(
            id=UUID(row["id"]),
            status=row["status"],
            student_id=UUID(row["student_id"]) if row.get("student_id") else None,
            subject=row.get("subject"),
            topic=row.get("topic"),
            confidence_flag=row.get("confidence_flag", "needs_review"),
            verified=row.get("verified", False),
            reviewed=row.get("reviewed", False),
            final_answer=row.get("final_answer"),
            created_at=row.get("created_at"),
        )
        for row in result.data or []
    ]


@router.patch("/questions/{question_id}/review")
async def review_question(
    question_id: UUID,
    payload: ReviewUpdate,
    _: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    """Approve, correct or hold back an answer. Fields that are left out keep their value."""
    supabase = get_supabase()
    found = (
        supabase.table("questions")
        .select("status, final_answer, confidence_flag")
        .eq("id", str(question_id))
        .limit(1)
        .execute()
    )
    if not found.data:
        raise HTTPException(status_code=404, detail="Question not found")
    question = found.data[0]
    if question["status"] in {"pending", "processing"}:
        # The pipeline would overwrite the review when it finishes.
        raise HTTPException(status_code=409, detail="This question is still being processed. Try again in a moment.")

    flag = payload.confidence_flag or question["confidence_flag"]
    answer = question["final_answer"] if payload.final_answer is None else payload.final_answer.strip()
    if flag == "needs_review":
        answer = None  # a held back answer is never shown
    elif not answer:
        raise HTTPException(status_code=422, detail="Add the answer before you approve this question.")

    update_payload = {
        "reviewed": payload.reviewed,
        "reviewed_at": utc_now_iso() if payload.reviewed else None,
        "updated_at": utc_now_iso(),
        "final_answer": answer,
        "confidence_flag": flag,
    }
    if payload.explanation is not None:
        update_payload["explanation"] = payload.explanation.strip()
    if answer != question["final_answer"]:
        update_payload["verified"] = False  # SymPy checked the old answer, not this one
    if answer:
        update_payload |= {"status": "completed", "error_message": None}

    result = (
        supabase.table("questions")
        .update(update_payload)
        .eq("id", str(question_id))
        .select("id")
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Question not found")
    return {"ok": True, "question_id": str(question_id)}
