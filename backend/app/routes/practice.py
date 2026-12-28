"""Check my working, Teach Aditi and the sample class. No sign-in and no AI model needed."""

import logging
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile

from app.auth import AuthUser, get_current_user, get_optional_user
from app.mathcore.checker import check_working
from app.mathcore.classroom import sample_class
from app.mathcore.misconceptions import CATALOGUE
from app.mathcore.parser import MathParseError
from app.mathcore.teach import LEVELS, build, check_fix, new_puzzle, practice_for, reasons
from app.models import CheckRequest, TeachAnswer
from app.services.llm import LLMRateLimitError, LLMServiceError, read_working
from app.services.supabase_client import get_supabase
from app.services.worker import MathTimeout, run_math

logger = logging.getLogger("aditi.practice")
router = APIRouter(tags=["practice"])

MAX_IMAGE_BYTES = 10 * 1024 * 1024


async def _maths(function, *args):
    try:
        return await run_math(function, *args)
    except MathParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except MathTimeout as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # SymPy raises many kinds of error on unusual input
        logger.exception("Maths check failed")
        raise HTTPException(status_code=422, detail="I could not check this working.") from exc


def _save_attempt(user_id: str, lines: list[str], report: dict) -> None:
    try:
        get_supabase().table("attempts").insert({
            "student_id": user_id, "lines": lines, "task": report["task"], "verdict": report["verdict"],
            "first_wrong": report["first_wrong"], "misconception": (report["misconception"] or {}).get("id"),
        }).execute()
    except Exception:
        logger.exception("Could not save an attempt")


@router.post("/check")
async def check(
    payload: CheckRequest,
    background: BackgroundTasks,
    user: Annotated[AuthUser | None, Depends(get_optional_user)],
) -> dict:
    report = await _maths(check_working, payload.lines, payload.task)
    mistake = report["misconception"]
    report["practice"] = practice_for(mistake["id"]) if mistake else None
    if user:
        background.add_task(_save_attempt, user.user_id, payload.lines, report)
    return report


@router.post("/read-working")
async def read_photo(
    _: Annotated[AuthUser, Depends(get_current_user)],
    image: UploadFile = File(...),
) -> dict:
    """Signed-in only, because each photo costs a call to the AI model."""
    if not (image.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="Upload must be an image")
    data = await image.read(MAX_IMAGE_BYTES + 1)
    if not data or len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=400, detail="Image must be under 10MB and not empty")
    try:
        lines, confidence = await read_working(data, image.content_type)
    except (LLMServiceError, LLMRateLimitError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"lines": lines, "confidence": confidence}


@router.get("/teach")
async def teach(level: str | None = None, avoid: Annotated[str, Query(max_length=600)] = "") -> dict:
    if level is not None and level not in LEVELS:
        raise HTTPException(status_code=422, detail="Unknown level")
    puzzle = new_puzzle(level, [a for a in avoid.split(",") if a])
    return {"id": puzzle.id, "level": puzzle.level, "title": puzzle.title, "lines": puzzle.lines,
            "says": puzzle.says}


@router.post("/teach")
async def teach_answer(payload: TeachAnswer) -> dict:
    """Three stages: find the line, name the reason, write the correct line."""
    try:
        puzzle = build(payload.id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Unknown puzzle") from exc
    if payload.line != puzzle.wrong_line:
        return {"stage": "line", "correct": False, "message": (
            "That is the question itself, so it is fine." if payload.line == 1 else
            "I checked that line and it holds. Look earlier." if payload.line > puzzle.wrong_line else
            "I checked that line and it holds. Look further down.")}
    if payload.reason is None and payload.fix is None:
        return {"stage": "line", "correct": True, "message": "Hmm, that line. What did I get wrong?",
                "reasons": reasons(puzzle)}
    info = CATALOGUE[puzzle.misconception]
    if payload.fix is None:
        right = payload.reason == puzzle.misconception
        return {"stage": "reason", "correct": right, "message": (
            "Oh, I see it now! What should I have written on that line?" if right else
            f"I don't think that is it. {info.hint}")}
    correct, message = await _maths(check_fix, puzzle, payload.fix)
    return {"stage": "fix", "correct": correct, "message": message,
            "learned": info.name if correct else None}


@router.get("/sample-class")
async def get_sample_class() -> dict:
    return await _maths(sample_class)
