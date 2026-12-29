"""A student's earlier questions. New ones are asked in ``ask.py``."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.auth import AuthUser, get_current_user
from app.config import get_settings
from app.models import QuestionResponse
from app.services.supabase_client import get_supabase

router = APIRouter(prefix="/questions", tags=["questions"])


def _signed_image_url(storage_path: str) -> str:
    settings = get_settings()
    supabase = get_supabase()
    return supabase.storage.from_(settings.storage_bucket).create_signed_url(storage_path, 3600)["signedURL"]


def _row_to_response(row: dict, can_review: bool = False) -> QuestionResponse:
    image_url = row.get("image_url")
    if image_url and not image_url.startswith("http"):
        try:
            image_url = _signed_image_url(image_url)
        except Exception:
            pass

    return QuestionResponse(
        id=UUID(row["id"]),
        status=row["status"],
        image_url=image_url,
        ocr_text=row.get("ocr_text"),
        ocr_confidence=row.get("ocr_confidence"),
        subject=row.get("subject"),
        topic=row.get("topic"),
        question_type=row.get("question_type"),
        solver_used=row.get("solver_used"),
        verified=row.get("verified", False),
        confidence_flag=row.get("confidence_flag", "needs_review"),
        final_answer=row.get("final_answer"),
        explanation=row.get("explanation"),
        error_message=row.get("error_message"),
        reviewed=row.get("reviewed", False),
        reviewed_at=row.get("reviewed_at"),
        level=row.get("level"),
        answer=row.get("answer"),
        created_at=row.get("created_at"),
        updated_at=row.get("updated_at"),
        can_review=can_review,
    )


@router.get("/{question_id}", response_model=QuestionResponse)
async def get_question(
    question_id: UUID,
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> QuestionResponse:
    settings = get_settings()
    supabase = get_supabase()
    query = supabase.table("questions").select("*").eq("id", str(question_id))
    is_admin = user.email in settings.admin_email_list
    if not is_admin:
        query = query.eq("student_id", user.user_id)

    result = query.limit(1).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Question not found")
    return _row_to_response(result.data[0], can_review=is_admin)


@router.get("", response_model=list[QuestionResponse])
async def list_my_questions(
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> list[QuestionResponse]:
    supabase = get_supabase()
    result = (
        supabase.table("questions")
        .select("*")
        .eq("student_id", user.user_id)
        .order("created_at", desc=True)
        .limit(50)
        .execute()
    )
    return [_row_to_response(row) for row in result.data or []]
