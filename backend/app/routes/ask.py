"""Ask any question. Works without an account, within a daily allowance."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool

from app.auth import AuthUser, get_current_user, get_optional_user
from app.config import get_settings
from app.models import AskRequest, Subject
from app.routes.images import read_image
from app.services.ask import NeedsAI, answer_question
from app.services.limits import ai_questions
from app.services.llm import LLMRateLimitError, LLMServiceError, read_question
from app.services.supabase_client import get_supabase
from app.services.worker import MathTimeout

logger = logging.getLogger("aditi.ask")
router = APIRouter(tags=["ask"])


def _save(user_id: str, answer: dict) -> None:
    explanation = "\n".join(f"{n}. {s['text']}" for n, s in enumerate(answer["steps"], start=1))
    calculated = answer["checked_by"] == "calculation"
    try:
        get_supabase().table("questions").insert({
            "student_id": user_id, "status": "completed", "ocr_text": answer["question"], "level": answer["level"],
            "subject": answer["subject"], "topic": answer["topic"], "answer": answer,
            "solver_used": "sympy" if calculated else "llm_only",
            "verified": calculated, "confidence_flag": answer["flag"],
            "final_answer": answer["answer"], "explanation": explanation,
        }).execute()
    except Exception:
        logger.exception("Could not save a question. Has supabase/schema.sql been run again after the update?")


def _may_use_ai(user: AuthUser | None, request: Request) -> bool:
    settings = get_settings()
    if not settings.ai_ready:
        return False
    if user:
        return ai_questions.take((f"user:{user.user_id}", settings.user_questions_per_day))
    address = request.client.host if request.client else "unknown"
    return ai_questions.take((f"guest:{address}", settings.guest_questions_per_day),
                             ("all guests", settings.all_guests_questions_per_day))


@router.post("/ask")
async def ask(
    payload: AskRequest,
    request: Request,
    user: Annotated[AuthUser | None, Depends(get_optional_user)],
) -> dict:
    try:
        answer = await answer_question(payload.question.strip(), payload.level, _may_use_ai(user, request),
                                       payload.subject)
    except NeedsAI as exc:
        if not get_settings().ai_ready:
            raise HTTPException(status_code=503, detail=(
                "This question needs an AI model, and none is connected yet. Add OPENROUTER_API_KEY to the backend. "
                "Until then I can answer typed maths and balance chemical equations.")) from exc
        raise HTTPException(status_code=429, detail=(
            "That is all the questions for today. Typed maths still works." if user else
            "That is all the free questions for today. Sign in to ask more. Typed maths still works.")) from exc
    except (LLMServiceError, LLMRateLimitError, MathTimeout) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if user:
        # Before the reply, because a serverless host can pause the app once the reply is sent.
        await run_in_threadpool(_save, user.user_id, answer)
    return answer


@router.post("/read-question")
async def read_photo_of_question(
    _: Annotated[AuthUser, Depends(get_current_user)],
    image: UploadFile = File(...),
    subject: Annotated[Subject | None, Form()] = None,
) -> dict:
    """The page answers this text at once, unless it was hard to read. The student can correct it and ask again."""
    data = await read_image(image)
    try:
        text, confidence, needs_diagram = await read_question(data, image.content_type, subject)
    except (LLMServiceError, LLMRateLimitError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"text": text, "confidence": confidence, "needs_diagram": needs_diagram}
