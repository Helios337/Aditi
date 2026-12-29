import pytest

from app.mathcore.checker import check_working
from app.mathcore.parser import MathParseError, parse_sympy
from app.mathcore.teach import TEMPLATES, build, check_fix, reasons
from tests.development import DEVELOPMENT
from tests.heldout import HELD_OUT


@pytest.mark.parametrize("lines, wrong, cause", DEVELOPMENT, ids=lambda v: str(v)[:50])
def test_development_solutions(lines, wrong, cause):
    report = check_working(lines)
    assert report["first_wrong"] == wrong
    assert (report["misconception"] or {}).get("id") == cause


@pytest.mark.parametrize("lines, wrong, _cause", HELD_OUT, ids=lambda v: str(v)[:50])
def test_held_out_solutions_find_the_line(lines, wrong, _cause):
    report = check_working(lines)
    assert report["first_wrong"] == wrong
    assert report["verdict"] == ("wrong" if wrong else "correct")


@pytest.mark.parametrize("name", TEMPLATES)
def test_every_puzzle_has_exactly_the_planted_mistake(name):
    for seed in range(4):
        puzzle = build(f"{name}-{seed}")
        report = check_working(puzzle.lines)
        assert report["first_wrong"] == puzzle.wrong_line, puzzle.lines
        assert report["misconception"]["id"] == name, puzzle.lines
        assert name in {r["id"] for r in reasons(puzzle)}
        assert len(reasons(puzzle)) == 4


def test_fix_is_checked():
    puzzle = build("lost_root_division-3")  # 2x^2 = 12x
    assert check_fix(puzzle, "x = 0 or x = 6")[0]
    assert not check_fix(puzzle, puzzle.lines[0])[0]  # copying the question is not a fix
    assert not check_fix(puzzle, puzzle.lines[1])[0]  # nor is repeating the mistake


@pytest.mark.parametrize("text", [
    "__import__('os').system('id')", "x.__class__", "lambda: 1", "9^9^9^9", "(((((" * 60,
    "x" * 500, "", "2 +", "hello there", "500!",
])
def test_parser_refuses_anything_but_maths(text):
    with pytest.raises(MathParseError):
        parse_sympy(text)


def test_integral_can_be_typed_on_a_normal_keyboard():
    report = check_working(["int_0^1 x^2 dx", "[x^3/3]_0^1", "1/3"])
    assert report["verdict"] == "correct"
    assert check_working(["int x^2 dx", "x^3/3 + C"])["verdict"] == "correct"


@pytest.mark.parametrize("lines", [
    ["∫_0^4 |x - 1| dx", "∫_0^1 (1 - x) dx + ∫_1^4 (x - 1) dx", "1/2 + 9/2", "5"],
    ["∫_-2^3 |x^2 - 1| dx", "∫_-2^-1 (x^2-1) dx + ∫_-1^1 (1-x^2) dx + ∫_1^3 (x^2-1) dx", "4/3 + 4/3 + 20/3", "28/3"],
    ["∫_0^2 floor(x) dx", "∫_1^2 1 dx", "1"],
    ["∫_4^0 |x - 1| dx", "-∫_0^4 |x - 1| dx", "-5"],
    ["∫_0^pi |cos(x)| dx", "2∫_0^(pi/2) cos(x) dx", "2"],
    ["∫_0^1 1/sqrt(x) dx", "[2sqrt(x)]_0^1", "2"],
    ["∫_0^oo e^(-x) dx", "[-e^(-x)]_0^oo", "1"],
    ["∫_-1^1 sqrt(x^2) dx", "2∫_0^1 x dx", "1"],
])
def test_correct_integrals_with_corners_are_accepted(lines):
    report = check_working(lines)
    assert report["first_wrong"] is None, report
    assert report["verdict"] == "correct", report


def test_unreadable_line_is_never_called_wrong():
    report = check_working(["x^2 = 4", "taking roots on both sides", "x = ±2"])
    assert report["first_wrong"] is None
    assert report["verdict"] == "unclear"
    assert report["steps"][1]["status"] == "unreadable"


def test_later_lines_are_credited_after_a_mistake():
    report = check_working(["3x + 5 = 11", "3x = 16", "x = 16/3"])
    assert [s["status"] for s in report["steps"]] == ["start", "wrong", "follows"]
