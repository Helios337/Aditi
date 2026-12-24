"""SymPy decides whether an answer is shown as verified, so a wrong answer must never pass."""

import pytest

from app.models import ProblemModel
from app.services.solver import solve_problem


def solve(question_type: str, expression: str | None, **extra):
    return solve_problem(
        ProblemModel(
            subject="math", topic="test", question_type=question_type, sympy_expression=expression, **extra
        )
    )


@pytest.mark.parametrize(
    "question_type,expression,answer",
    [
        ("solve_equation", "2*x + 3 = 7", "2"),
        ("solve_equation", "2x = 6", "3"),
        ("solve_equation", "x^2 + 3*x - 4 = 0", "-4, 1"),
        ("solve_equation", "x**2 + 3*x - 4", "-4, 1"),
        ("other", "3*x = 12", "4"),
        ("solve_equation", r"\frac{x}{2} = 5", "10"),
        ("differentiate", "x**3", "3*x**2"),
        ("integrate", "2*x", "x**2"),
        ("simplify", "(x**2 - 1)/(x - 1)", "x + 1"),
        ("simplify", r"\frac{\sqrt{16}}{2}", "2"),
    ],
)
def test_solved_and_verified(question_type, expression, answer):
    result = solve(question_type, expression)
    assert result.final_answer == answer, result.solve_steps
    assert result.verified and result.confidence_flag == "verified"


def test_limit_uses_the_point_from_the_question():
    result = solve("limit", "(x**2 - 1)/(x - 1)", limit_point="1")
    assert result.final_answer == "2" and result.confidence_flag == "verified"
    assert solve("limit", "1/x", limit_point="oo").final_answer == "0"


def test_limit_without_a_point_goes_to_review():
    result = solve("limit", "(x**2 - 1)/(x - 1)")
    assert result.confidence_flag == "needs_review" and result.final_answer is None


def test_equation_without_a_solution_goes_to_review():
    result = solve("solve_equation", "x = x + 1")
    assert result.confidence_flag == "needs_review" and result.final_answer is None


def test_model_answer_alone_is_never_verified():
    for expression in (None, "this is not maths ((("):
        result = solve("other", expression, llm_answer="42")
        assert result.final_answer == "42"
        assert result.confidence_flag == "unverified" and not result.verified


def test_nothing_to_solve_goes_to_review():
    assert solve("other", None).confidence_flag == "needs_review"
