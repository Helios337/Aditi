"""Decide what may be shown as the answer to a question, and how sure we are."""

from app.mathcore import compare as cmp
from app.mathcore.parser import MathParseError, parse_sympy
from app.mathcore.plan import PlanError, match_option, run_plan
from app.models import ProblemModel, SolveResult


def _agrees(value, text: str) -> bool | None:
    """Does the model's own answer match? None when it cannot be compared."""
    try:
        wanted = [parse_sympy(part.split("=")[-1]) for part in text.split(",")]
        mine = value if isinstance(value, list) else [value]
        if any(not hasattr(m, "free_symbols") or not hasattr(m, "is_number") for m in mine):
            return None
        return len(mine) == len(wanted) and all(
            any(cmp.compare_expressions(m, w)[0] for w in wanted) for m in mine)
    except (MathParseError, cmp.CannotCheck, TypeError, AttributeError, ValueError):
        return None


def solve_problem(problem: ProblemModel) -> SolveResult:
    if not problem.plan:
        return _without_solver(problem, "This question could not be written as a calculation.")
    try:
        result = run_plan(problem.plan)
    except (PlanError, MathParseError, cmp.CannotCheck) as exc:
        return _without_solver(problem, str(exc), failed=True)
    except Exception as exc:  # SymPy raises many kinds of error on unusual input
        return _without_solver(problem, f"The solver stopped: {type(exc).__name__}", failed=True)

    answer, notes, flag = result.text, None, "verified" if result.verified else "unverified"
    letter, comparable = match_option(result.value, problem.options) if problem.options else (None, False)
    if letter:
        answer = f"({letter}) {result.text}"
    elif comparable:
        flag, notes = "needs_review", "The calculated answer is not one of the options."
    elif problem.llm_answer and _agrees(result.value, problem.llm_answer) is False:
        flag, notes = "needs_review", "The calculation and the AI's own answer disagree."
    if flag == "unverified":
        notes = "The result could not be checked a second way."
    return SolveResult(solver_used="sympy", verified=flag == "verified", confidence_flag=flag,
                       final_answer=answer, solve_steps=result.log, verification_notes=notes)


def _without_solver(problem: ProblemModel, reason: str, failed: bool = False) -> SolveResult:
    return SolveResult(
        solver_used="llm_only", verified=False,
        confidence_flag="unverified" if problem.llm_answer else "needs_review",
        final_answer=problem.llm_answer, solve_steps=[reason],
        verification_notes="Not checked by the solver.", plan_error=reason if failed else None)
