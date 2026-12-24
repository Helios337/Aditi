from sympy import (
    Eq,
    diff,
    integrate,
    limit,
    parse_expr,
    simplify,
    solve,
    sympify,
)
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    standard_transformations,
)

from app.models import ProblemModel, SolveResult
from app.services.ocr import normalize_for_sympy

TRANSFORMATIONS = standard_transformations + (implicit_multiplication_application, convert_xor)


def _parse_expression(expression: str, variable: str):
    """Parse an expression, or an equation written with one equals sign."""
    normalized = normalize_for_sympy(expression)
    if normalized.count("=") == 1:
        left, right = normalized.split("=")
        return Eq(_parse_side(left, variable), _parse_side(right, variable), evaluate=False)
    return _parse_side(normalized, variable)


def _parse_side(normalized: str, variable: str):
    local_dict = {variable: sympify(variable)}
    try:
        return parse_expr(normalized, transformations=TRANSFORMATIONS, local_dict=local_dict)
    except Exception:
        return sympify(normalized, locals=local_dict)


def solve_problem(problem: ProblemModel) -> SolveResult:
    if not problem.sympy_expression:
        if problem.llm_answer:
            return SolveResult(
                solver_used="llm_only",
                verified=False,
                confidence_flag="unverified",
                final_answer=problem.llm_answer,
                solve_steps=["Problem could not be parsed for SymPy.", "Using LLM-proposed answer only."],
                verification_notes="Not independently verified by SymPy.",
            )
        return SolveResult(
            solver_used="llm_only",
            verified=False,
            confidence_flag="needs_review",
            final_answer=None,
            solve_steps=["No SymPy expression available."],
            verification_notes=problem.needs_review_reason or "Manual review required.",
        )

    variable = problem.sympy_variable or "x"
    steps: list[str] = []
    try:
        expr = _parse_expression(problem.sympy_expression, variable)
        steps.append(f"Parsed expression: {expr}")

        qtype = problem.question_type.lower()
        var = sympify(variable)

        if qtype in {"solve_equation", "equation"} and not isinstance(expr, Eq):
            expr = Eq(expr, 0, evaluate=False)
            steps.append(f"Read as an equation: {expr.lhs} = 0")

        if isinstance(expr, Eq):
            solutions = solve(expr, var)
            steps.append(f"Solved equation for {variable}: {solutions}")
            final = ", ".join(str(s) for s in solutions) if solutions else None
        elif qtype == "differentiate":
            result = diff(expr, var)
            steps.append(f"Derivative: {result}")
            final = str(simplify(result))
        elif qtype == "integrate":
            result = integrate(expr, var)
            steps.append(f"Integral: {result}")
            final = str(simplify(result))
        elif qtype == "limit":
            if not problem.limit_point:
                return SolveResult(
                    solver_used="sympy",
                    verified=False,
                    confidence_flag="needs_review",
                    final_answer=None,
                    solve_steps=steps,
                    verification_notes="The question does not say which value the variable approaches.",
                )
            point = _parse_side(normalize_for_sympy(problem.limit_point), variable)
            result = limit(expr, var, point)
            steps.append(f"Limit as {variable} approaches {point}: {result}")
            final = str(simplify(result))
        elif qtype == "simplify":
            result = simplify(expr)
            steps.append(f"Simplified: {result}")
            final = str(result)
        else:
            result = simplify(expr)
            steps.append(f"Evaluated: {result}")
            final = str(result)

        if final is None:
            return SolveResult(
                solver_used="sympy",
                verified=False,
                confidence_flag="needs_review",
                final_answer=None,
                solve_steps=steps,
                verification_notes="SymPy did not find a closed-form solution.",
            )

        verified = not isinstance(expr, Eq) or _solutions_hold(expr, var, solutions)
        confidence_flag = "verified" if verified else "needs_review"
        return SolveResult(
            solver_used="sympy",
            verified=verified,
            confidence_flag=confidence_flag,
            final_answer=final,
            solve_steps=steps,
            verification_notes=None if verified else "SymPy result failed verification checks.",
        )
    except Exception as exc:
        if problem.llm_answer:
            return SolveResult(
                solver_used="llm_only",
                verified=False,
                confidence_flag="unverified",
                final_answer=problem.llm_answer,
                solve_steps=steps + [f"SymPy error: {exc}"],
                verification_notes="SymPy failed; using LLM-proposed answer.",
            )
        return SolveResult(
            solver_used="sympy",
            verified=False,
            confidence_flag="needs_review",
            final_answer=None,
            solve_steps=steps + [f"SymPy error: {exc}"],
            verification_notes=str(exc),
        )


def _solutions_hold(equation: Eq, var, solutions: list) -> bool:
    """Put every solution back into the equation and check both sides agree."""
    try:
        return all(simplify(equation.lhs.subs(var, s) - equation.rhs.subs(var, s)) == 0 for s in solutions)
    except Exception:
        return False
