import asyncio
import logging
from uuid import UUID

from app.auth import utc_now_iso
from app.models import ProblemModel, SolveResult
from app.services.llm import (
    LLMRateLimitError,
    LLMServiceError,
    generate_explanation,
    model_problem,
    read_question,
)
from app.services.llm_utils import friendly_llm_error
from app.services.solver import solve_problem
from app.services.supabase_client import get_supabase
from app.services.worker import MathTimeout, run_math

logger = logging.getLogger("aditi.pipeline")

LOW_CONFIDENCE = 0.6


def _write(question_id: UUID, payload: dict) -> None:
    payload = {**payload, "updated_at": utc_now_iso()}
    get_supabase().table("questions").update(payload).eq("id", str(question_id)).execute()


async def _update_question(question_id: UUID, payload: dict) -> None:
    await asyncio.to_thread(_write, question_id, payload)


async def _solve(problem: ProblemModel) -> SolveResult:
    try:
        return await run_math(solve_problem, problem)
    except MathTimeout as exc:
        return SolveResult(solver_used="sympy", verified=False, confidence_flag="needs_review",
                           final_answer=None, solve_steps=[str(exc)], plan_error=str(exc))


async def answer_question(text: str) -> tuple[ProblemModel, SolveResult]:
    """Plan and solve. A plan that fails gets one more try with the error as feedback."""
    problem = await model_problem(text)
    result = await _solve(problem)
    if result.plan_error:
        second = await model_problem(text, feedback=result.plan_error)
        retry = await _solve(second)
        if not retry.plan_error:
            return second, retry
    return problem, result


async def process_question(question_id: UUID, image_bytes: bytes, content_type: str) -> None:
    try:
        await _update_question(question_id, {"status": "processing"})
        text, confidence, needs_diagram = await read_question(image_bytes, content_type)
        await _update_question(question_id, {"ocr_text": text or None, "ocr_confidence": confidence})
        if not text:
            raise LLMServiceError("I could not read any text in this photo. Try a sharper, closer picture.")

        problem, result = await answer_question(text)
        flag = result.confidence_flag
        if confidence < LOW_CONFIDENCE or needs_diagram or problem.needs_review_reason:
            flag = "needs_review"
        shown = None if flag == "needs_review" else result.final_answer

        explanation = await generate_explanation(
            ocr_text=text, problem=problem, final_answer=shown,
            solve_steps=result.solve_steps, confidence_flag=flag,
        )
        await _update_question(question_id, {
            "status": "completed",
            "subject": problem.subject,
            "topic": problem.topic,
            "question_type": problem.question_type,
            "solver_used": result.solver_used,
            "verified": flag == "verified",
            "confidence_flag": flag,
            "final_answer": shown,
            "explanation": explanation,
        })
    except Exception as exc:
        logger.exception("Question %s failed", question_id)
        known = isinstance(exc, (LLMRateLimitError, LLMServiceError))
        await _update_question(question_id, {
            "status": "failed",
            "error_message": str(exc) if known else friendly_llm_error(exc),
            "confidence_flag": "needs_review",
        })
