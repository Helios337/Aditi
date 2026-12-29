import pytest

from app.mathcore.plan import PlanError, match_option, run_plan
from app.models import ProblemModel
from app.services.llm import _extract_json
from app.services.solver import solve_problem
from tests.jee_plans import JEE_PLANS


@pytest.mark.parametrize("question, level, plan, answer", JEE_PLANS, ids=[p[0][:50] for p in JEE_PLANS])
def test_jee_plans(question, level, plan, answer):
    result = run_plan(plan)
    assert match_option(result.value, {"A": answer})[0] == "A", result.text
    assert result.verified


@pytest.mark.parametrize("plan", [
    [], [{"op": "system", "expr": "x"}], [{"op": "evaluate", "expr": "r_5+1"}],
    [{"op": "limit", "expr": "|x|/x", "point": "0"}], [{"op": "maximum", "expr": "x^2"}],
    [{"op": "evaluate"}],
])
def test_bad_plans_are_refused(plan):
    with pytest.raises(PlanError):
        run_plan(plan)


LIMIT = [{"op": "limit", "expr": "(x^2-4)/(x-2)", "point": "2"}]


def test_answer_must_be_one_of_the_options():
    right = solve_problem(ProblemModel(plan=LIMIT, options={"A": "2", "B": "4", "C": "0", "D": "1"}))
    assert (right.confidence_flag, right.final_answer) == ("verified", "(B) 4")
    wrong = solve_problem(ProblemModel(plan=LIMIT, options={"A": "2", "B": "3", "C": "0", "D": "1"}))
    assert wrong.confidence_flag == "needs_review"


def test_disagreement_with_the_model_needs_review():
    assert solve_problem(ProblemModel(plan=LIMIT, llm_answer="7")).confidence_flag == "needs_review"
    assert solve_problem(ProblemModel(plan=LIMIT, llm_answer="4")).confidence_flag == "verified"


def test_answer_without_a_plan_is_never_verified():
    result = solve_problem(ProblemModel(llm_answer="42"))
    assert (result.verified, result.confidence_flag) == (False, "unverified")


def test_json_is_found_in_messy_replies():
    assert _extract_json('<think>{maybe}</think>```json\n{"a": 1}\n```') == {"a": 1}
    assert _extract_json(r'{"text": "\sqrt{x}"}') == {"text": r"\sqrt{x}"}
