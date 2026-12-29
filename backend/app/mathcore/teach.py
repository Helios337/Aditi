"""Teach Aditi: worked solutions with one planted mistake for the student to find.

A puzzle is built from its id alone, so nothing is stored and the answer never
has to be sent to the browser first.
"""

import random
import re
from dataclasses import dataclass

from app.mathcore.checker import check_working
from app.mathcore.lines import clean
from app.mathcore.misconceptions import CATALOGUE
from app.mathcore.parser import MathParseError, normalize

LEVELS = ("Foundation", "JEE Main", "JEE Advanced")


@dataclass(frozen=True)
class Puzzle:
    id: str
    level: str
    title: str
    lines: list[str]
    wrong_line: int
    misconception: str
    says: str  # what Aditi says about her own work


def _signed(value: int) -> str:
    return f"+ {value}" if value >= 0 else f"- {-value}"


def _power_over_sum(r):
    a, c = r.choice([(3, 5), (5, 13), (6, 10), (8, 17), (9, 15)])
    k = c * c - a * a
    return "Solve for x", [f"(x + {a})^2 = {c * c}", f"x^2 + {a * a} = {c * c}", f"x^2 = {k}", f"x = ±{round(k ** 0.5)}"], 2, \
        "I squared both parts of the bracket. Quick and neat!"


def _lost_root(r):
    k, m = r.choice([2, 3, 4]), r.randint(2, 6)
    return "Solve for x", [f"{k}x^2 = {k * m}x", f"{k}x = {k * m}", f"x = {m}"], 2, \
        "There was an x on both sides, so I cancelled it."


def _sign_distribution(r):
    a, b, c = r.randint(8, 12), r.randint(2, 5), r.randint(1, 3)
    return "Solve for x", [f"{a} - (x - {b}) = {c}", f"{a} - x - {b} = {c}", f"{a - b} - x = {c}", f"x = {a - b - c}"], 2, \
        "I just removed the bracket. It was only in the way."


def _negative_root(r):
    a, b = r.randint(1, 6), r.randint(7, 9)
    return "Solve for x", [f"(x - {a})^2 = {b * b}", f"x - {a} = {b}", f"x = {a + b}"], 2, \
        "I took the square root of both sides."


def _factor_sign(r):
    p, q = r.sample(range(1, 8), 2)
    return "Solve for x", [f"x^2 - {p + q}x + {p * q} = 0", f"(x + {p})(x + {q}) = 0", f"x = -{p} or x = -{q}"], 2, \
        f"{p} and {q} multiply to {p * q}, so those must be the factors."


def _inequality_flip(r):
    k, m, a = r.randint(2, 5), r.randint(2, 6), r.randint(1, 9)
    return "Solve the inequality", [f"{a} - {k}x < {a + k * m}", f"-{k}x < {k * m}", f"x < -{m}"], 3, \
        f"I divided both sides by -{k}."


def _unknown_sign(r):
    a, b = r.randint(1, 5), r.randint(1, 4)
    return "Solve the inequality", [f"(x + {a})/(x - {b}) > 2", f"x + {a} > 2(x - {b})", f"x < {a + 2 * b}"], 2, \
        "I multiplied across to get rid of the fraction."


def _inequality_square(r):
    a = r.randint(2, 9)
    return "Solve the inequality", [f"x^2 - {a * a} < 0", f"x^2 < {a * a}", f"x < {a}"], 3, \
        "Then I took the square root of both sides."


def _extraneous(r):
    n, b = r.choice([2, 3, 4]), r.randint(1, 3)
    a = n * (n - 1) - b
    if a == 0:
        b, a = b + 1, -1
    return "Solve for x", [f"sqrt(x {_signed(a)}) = x - {b}", f"x {_signed(a)} = x^2 - {2 * b}x + {b * b}",
                           f"x^2 - {2 * b + 1}x {_signed(b * b - a)} = 0", f"x = {b + n} or x = {b + 1 - n}"], 4, \
        "Squaring removed the root, and then it was an easy quadratic. Two answers!"


def _log_rules(r):
    root, a = r.randint(2, 5), r.randint(1, 4)
    b = root * (root + a)
    return "Solve for x", [f"ln(x) + ln(x + {a}) = ln({b})", f"ln(2x + {a}) = ln({b})", f"2x + {a} = {b}",
                           f"x = {b - a}/2"], 2, "I put both logs together by adding what was inside."


def _trig_identity(r):
    k = r.randint(3, 6)
    return "Simplify", [f"cos(2x) + {k}sin(x)^2", f"1 + 2sin(x)^2 + {k}sin(x)^2", f"1 + {k + 2}sin(x)^2"], 2, \
        "I remembered the double angle formula. I think."


def _product_rule(r):
    n, (f, df) = r.randint(2, 4), r.choice([("sin(x)", "cos(x)"), ("ln(x)", "(1/x)")])
    power = f"{n}x" if n == 2 else f"{n}x^{n - 1}"
    return "Differentiate", [f"y = x^{n} {f}", f"dy/dx = {power} * {df}"], 2, \
        "I differentiated each part and multiplied them."


def _chain_rule(r):
    a, b, n = r.randint(2, 5), r.randint(1, 6), r.randint(3, 5)
    if r.random() < 0.5:
        return "Differentiate", [f"y = ({a}x + {b})^{n}", f"dy/dx = {n}({a}x + {b})^{n - 1}"], 2, \
            "Bring the power down, take one off. Done!"
    return "Differentiate", [f"y = sin({a}x^2 + {b})", f"dy/dx = cos({a}x^2 + {b})"], 2, "sin becomes cos. Easy!"


def _quotient_rule(r):
    a = r.randint(1, 9)
    return "Differentiate", [f"y = x/(x^2 + {a})", "dy/dx = 1/(2x)"], 2, \
        "I differentiated the top and then the bottom."


def _inner_constant(r):
    a = r.randint(2, 7)
    if r.random() < 0.5:
        return "Integrate", [f"∫cos({a}x) dx", f"{a}sin({a}x) + C"], 2, "cos goes to sin, and the number comes out in front."
    return "Integrate", [f"∫sin({a}x) dx", f"-{a}cos({a}x) + C"], 2, "sin goes to -cos, and the number comes out in front."


def _integral_of_product(r):
    a, (f, g) = r.randint(2, 5), r.choice([("e^x", "e^x"), ("cos(x)", "sin(x)")])
    return "Integrate", [f"∫{2 * a}x {f} dx", f"{a}x^2 {g} + C"], 2, "I integrated each part and multiplied them."


def _abs_ignored(r):
    a = r.randint(1, 3)
    b = a + r.randint(1, 3)
    return "Evaluate", [f"∫_0^{b} |x - {a}| dx", f"∫_0^{b} (x - {a}) dx", f"[x^2/2 - {'' if a == 1 else a}x]_0^{b}",
                        f"{b * b - 2 * a * b}/2"], 2, "I took off the modulus signs so that I could integrate."


def _limits_unchanged(r):
    a, b, n = r.randint(1, 3), r.randint(1, 2), r.randint(2, 3)
    return "Evaluate", [f"∫_0^{b} 2x(x^2 + {a})^{n} dx", f"∫_0^{b} u^{n} du", f"[u^{n + 1}/{n + 1}]_0^{b}",
                        f"{b ** (n + 1)}/{n + 1}"], 2, f"I let u = x^2 + {a}, so du = 2x dx. That fits perfectly!"


def _sqrt_square(r):
    a, b = r.randint(1, 4), r.randint(5, 9)
    return "Evaluate", [f"∫_-{a}^{b} sqrt(x^2) dx", f"∫_-{a}^{b} x dx", f"[x^2/2]_-{a}^{b}", f"{b * b - a * a}/2"], 2, \
        "A square root undoes a square, so it is just x."


TEMPLATES = {
    "power_over_sum": (LEVELS[0], _power_over_sum), "lost_root_division": (LEVELS[0], _lost_root),
    "sign_distribution": (LEVELS[0], _sign_distribution), "dropped_negative_root": (LEVELS[0], _negative_root),
    "factor_sign": (LEVELS[0], _factor_sign), "inequality_flip": (LEVELS[0], _inequality_flip),
    "inequality_square": (LEVELS[1], _inequality_square), "extraneous_root": (LEVELS[1], _extraneous),
    "log_rules": (LEVELS[1], _log_rules), "trig_identity": (LEVELS[1], _trig_identity),
    "product_rule": (LEVELS[1], _product_rule), "chain_rule": (LEVELS[1], _chain_rule),
    "quotient_rule": (LEVELS[1], _quotient_rule), "inner_constant": (LEVELS[1], _inner_constant),
    "inequality_unknown_sign": (LEVELS[2], _unknown_sign), "integral_of_product": (LEVELS[2], _integral_of_product),
    "abs_ignored": (LEVELS[2], _abs_ignored), "limits_unchanged": (LEVELS[2], _limits_unchanged),
    "sqrt_square": (LEVELS[2], _sqrt_square),
}


def build(puzzle_id: str) -> Puzzle:
    match = re.fullmatch(r"([a-z_]+)-(\d{1,6})", puzzle_id)
    if not match or match[1] not in TEMPLATES:
        raise KeyError(puzzle_id)
    level, make = TEMPLATES[match[1]]
    title, lines, wrong, says = make(random.Random(int(match[2])))
    return Puzzle(puzzle_id, level, title, lines, wrong, match[1], says)


def new_puzzle(level: str | None, avoid: list[str] | None = None) -> Puzzle:
    names = [n for n, (lv, _) in TEMPLATES.items() if level is None or lv == level]
    if not names:
        raise KeyError(level or "")
    fresh = [n for n in names if n not in (avoid or [])] or names
    return build(f"{random.choice(fresh)}-{random.randint(1, 999999)}")


def reasons(puzzle: Puzzle) -> list[dict]:
    """The true reason and three others, in a fixed order for this puzzle."""
    rng = random.Random(puzzle.id)
    topic = CATALOGUE[puzzle.misconception].topic
    others = [m for m in CATALOGUE if m != puzzle.misconception]
    near = [m for m in others if CATALOGUE[m].topic == topic and m in TEMPLATES]
    far = [m for m in others if m in TEMPLATES and m not in near]
    chosen = (rng.sample(near, min(2, len(near))) + rng.sample(far, 3))[:3] + [puzzle.misconception]
    rng.shuffle(chosen)
    return [{"id": m, "text": CATALOGUE[m].idea} for m in chosen]


def _squash(line: str) -> str:
    return re.sub(r"\s+", "", normalize(clean(line)))


def practice_for(misconception: str, question: str) -> dict | None:
    """A fresh question where the same mistake is tempting, other than the one just checked."""
    if misconception not in TEMPLATES:
        return None
    for _ in range(50):  # some mistakes have only a few questions, so the same one can come up again
        puzzle = build(f"{misconception}-{random.randint(1, 999999)}")
        if _squash(puzzle.lines[0]) != _squash(question):
            return {"title": puzzle.title, "question": puzzle.lines[0]}
    return None


def check_fix(puzzle: Puzzle, fix: str) -> tuple[bool, str]:
    """Is this a correct replacement for the line Aditi got wrong?"""
    before = puzzle.lines[: puzzle.wrong_line - 1]
    try:
        if _squash(fix) in {_squash(line) for line in before}:
            return False, "That is the line before it. Take the next step from there."
        report = check_working([*before, fix])
    except MathParseError as exc:
        return False, str(exc)
    last = report["steps"][-1]
    if last["status"] == "ok" and report["verdict"] == "correct":
        return True, "Yes, that line is right."
    if last["status"] in {"unreadable", "unchecked"}:
        return False, last["note"]
    if last["status"] == "warn":
        return False, "One of those values does not fit the first line."
    return False, report["witness"] or "That line does not follow from the one before."
