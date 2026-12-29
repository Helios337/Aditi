"""Answer one question, from any subject and class.

Typed maths always goes straight to the solver. For the rest, the class decides:

KG to Class 10: one AI model answers from a web search, and another checks the question and the answer.

Class 11, 12, JEE, NEET, or no class chosen:

1. ``solve``: typed maths goes straight to the solver. A question in words is
   first turned into a plan by the AI model. Facts and essays have no plan.
2. ``teach``: a second AI call writes hints and steps for the student's class.
   For a checked answer, its steps must reach that answer.
   For anything else, it answers again without seeing the first answer.
3. The answers are compared. Texts that cannot be compared go to a checking model. Then the student is told what was checked and what was not.
"""

import logging

from app.mathcore.answers import mentions, same_answer
from app.mathcore.quick import basic_lesson, read, starting_line
from app.models import ProblemModel, SolveResult
from app.services.llm import (
    LLMRateLimitError,
    LLMServiceError,
    answer_from_web,
    check_answer,
    model_problem,
    write_lesson,
)
from app.services.solver import solve_problem
from app.services.worker import MathTimeout, run_math

logger = logging.getLogger("aditi.ask")

WEB_LEVELS = {"kg", *(str(n) for n in range(1, 11))}


class NeedsAI(Exception):
    """This question is in words, and no AI model may be used for it."""


async def _solve(problem: ProblemModel) -> SolveResult:
    try:
        return await run_math(solve_problem, problem)
    except MathTimeout as exc:
        return SolveResult(solver_used="llm_only", verified=False,
                           confidence_flag="unverified" if problem.llm_answer else "needs_review",
                           final_answer=problem.llm_answer, solve_steps=[str(exc)], plan_error=str(exc))


async def _plan_and_solve(question: str, level: str, subject: str | None) -> tuple[ProblemModel, SolveResult]:
    """A plan that fails gets one more try with the error as feedback."""
    problem = await model_problem(question, level, subject=subject)
    result = await _solve(problem)
    if result.plan_error:
        try:
            second = await model_problem(question, level, feedback=result.plan_error, subject=subject)
        except (LLMServiceError, LLMRateLimitError):
            return problem, result
        retry = await _solve(second)
        if not retry.plan_error:
            return second, retry
    return problem, result


async def _same(a: str | None, b: str | None) -> bool | None:
    if not a or not b:
        return None
    try:
        return await run_math(same_answer, a, b)
    except Exception:  # a comparison that fails is a comparison we do not have
        return None


async def _check(question: str, level: str, answer: str, pages: list[dict]) -> dict | None:
    """None when the check itself failed. The answer is still shown then, marked as not checked."""
    try:
        return await check_answer(question, level, answer, pages)
    except (LLMServiceError, LLMRateLimitError) as exc:
        logger.warning("No check for this answer: %s", exc)
        return None


def _doubt(check: dict | None) -> str | None:
    """Why the answer should not be relied on, or None."""
    if check and check["problem"]:
        return f"There may be a mistake in the question: {check['problem']}"
    if check and check["verdict"] == "wrong":
        return f"A second AI model checked this and disagreed. {check['reason']} Do not rely on this one yet."
    return None


async def _answer_from_web(question: str, level: str, subject: str | None) -> dict:
    lesson, pages = await answer_from_web(question, level, subject)
    check = await _check(question, level, lesson["answer"], pages)
    agreed = bool(check) and check["verdict"] == "correct"
    if doubt := _doubt(check):
        flag, note = "needs_review", doubt
    elif agreed and check["supported"]:
        flag, note = "verified", "A second AI model compared this answer with the web pages below and agreed."
    elif agreed:
        flag, note = "unverified", "A second AI model agreed, but the web pages did not confirm it. Compare it with your textbook."
    else:
        flag, note = "unverified", "This answer could not be checked a second time. Compare it with your textbook."
    return {
        "question": question, "level": level, **lesson, "flag": flag, "note": note, "work": None, "used_ai": True,
        "checked_by": "web" if flag == "verified" else None,
        "sources": [{"url": page["url"], "title": page["title"]} for page in pages],
    }


async def answer_question(question: str, level: str, use_ai: bool, subject: str | None = None) -> dict:
    quick = await run_math(read, question)
    problem = result = lesson = None
    if quick:
        problem = ProblemModel(subject=quick.subject, topic=quick.topic, plan=quick.plan)
        result = await _solve(problem)
        if result.plan_error:
            if not use_ai:
                raise LLMServiceError(result.plan_error + ".")
            quick = None
        else:
            lesson = await run_math(basic_lesson, quick.plan)
            result = result.model_copy(update={"final_answer": lesson["answer"]})
    if not quick:
        if not use_ai:
            raise NeedsAI
        if level in WEB_LEVELS:
            return await _answer_from_web(question, level, subject)
        problem, result = await _plan_and_solve(question, level, subject)

    written = None
    if use_ai:
        try:
            written = await write_lesson(question, level, problem, result)
        except (LLMServiceError, LLMRateLimitError) as exc:
            logger.warning("No lesson for this question: %s", exc)
            if not result.final_answer:
                raise
    flag, note, answer = await _judge(problem, result, written, in_words=not quick, question=question, level=level)
    if quick and flag == "needs_review":
        # The calculation needed no AI, so a slip in the AI's wording must not cast doubt on it.
        flag, note, answer = await _judge(problem, result, None, in_words=False)
        written = None
    lesson = written or lesson or {"hints": [], "steps": [{"text": s, "why": ""} for s in result.solve_steps],
                                   "trap": None, "practice": None}
    start = await run_math(starting_line, problem.plan) if problem.plan and flag != "needs_review" else None
    return {
        "question": question, "level": level, "subject": problem.subject, "topic": problem.topic,
        "answer": answer, "flag": flag, "note": note,
        "hints": lesson["hints"], "steps": lesson["steps"], "trap": lesson["trap"], "practice": lesson["practice"],
        "work": {"line": start[0], "task": start[1]} if start else None,
        "used_ai": bool(written) or not quick,
        "checked_by": "calculation" if flag == "verified" else None, "sources": [],
    }


CALCULATED = "A calculation gave this answer, and a second method confirmed it."


async def _judge(problem: ProblemModel, result: SolveResult, written: dict | None,
                 in_words: bool, question: str = "", level: str = "auto") -> tuple[str, str, str | None]:
    """Return (flag, what was and was not checked, answer to show)."""
    first, second = result.final_answer, (written or {}).get("answer")
    calculated = result.solver_used == "sympy"
    if problem.needs_review_reason:
        return "needs_review", f"Something may be missing: {problem.needs_review_reason}", second or first
    if result.confidence_flag == "needs_review" and calculated:
        others = " and ".join(dict.fromkeys(a for a in (first, problem.llm_answer) if a))
        return "needs_review", f"{result.verification_notes} I got {others}. Do not rely on this one yet.", second or first
    agree = await _same(first, second)
    if agree is False:
        return "needs_review", f"I worked this out twice and got two answers: {first} and {second}. Do not rely on either yet.", second
    if calculated:
        stated = bool(second) and (agree or await run_math(mentions, second, first))
        shown = second if stated and len(second) <= 200 else first
        if result.verified and not in_words:
            return "verified", CALCULATED, shown
        if result.verified and (stated or not second):
            # Name what was calculated. The rest of the answer is not covered by the check.
            return "verified", (f"What was checked: {first}. A second method gave the same result. "
                                "Check that I read the question correctly."), shown
        if result.verified:
            return "unverified", (f"A calculation gave {first}, but I could not match it to my written answer: "
                                  f"{second}"), first
        return "unverified", result.verification_notes or "The result could not be checked a second way.", shown
    if agree:
        return "unverified", "Two separate AI attempts gave the same answer. No calculation could check it.", second
    if second:
        check = await _check(question, level, second, [])
        if doubt := _doubt(check):
            return "needs_review", doubt, second
        if check and check["verdict"] == "correct":
            return "unverified", "A second AI model checked this and agreed. No calculation could check it.", second
    return "unverified", "This answer comes from an AI model and no calculation could check it. Compare it with your textbook.", second or first
