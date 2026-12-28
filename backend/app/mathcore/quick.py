"""Answer typed maths and chemical equations directly, with no AI model.

``read`` turns text such as "solve x^2 - 5x + 6 = 0" or "Fe + O2 -> Fe2O3" into a
solver plan, or returns None when the question needs a language model.
``basic_lesson`` writes hints and steps for it from templates.
"""

import re
from dataclasses import dataclass

import sympy as sp

from app.mathcore import chemistry as chem
from app.mathcore import compare as cmp
from app.mathcore.lines import has_relation, parse_relation_line
from app.mathcore.parser import MathParseError, parse, parse_sympy, symbol, to_sympy
from app.mathcore.plan import _show, run_plan


@dataclass
class Quick:
    subject: str
    topic: str
    plan: list[dict]


_POLITE = re.compile(
    r"^(?:q(?:uestion)?\s*\d*\s*[.:)]|please|can you|could you|what is|what's|what are|how much is|find|calculate|evaluate"
    r"|compute|work out|determine|solve for [a-z]\b|solve|the (?:exact )?value of|the solutions? of|the roots? of"
    r"|the answer (?:to|of)|the equation|the inequality|the integral|the derivative|:|-(?=\s))\s*", re.IGNORECASE)
_WRT = re.compile(r"\s*(?:,?\s*(?:with respect to|w\.?r\.?t\.?)\s*([a-z]))\s*$", re.IGNORECASE)
_LIMIT = re.compile(r"^(?:the )?lim(?:it)?\s*_?\s*[({]?\s*([a-z])\s*(?:->|→|\bto\b|tends to|approaches)\s*"
                    r"([^\s,)}]+)\s*[)}]?\s*(?:of\b)?\s*(.+)$", re.IGNORECASE)


def _strip(text: str) -> tuple[str, str]:
    """Remove polite words. Returns (what is left, the last word removed)."""
    verb = ""
    while match := _POLITE.match(text):
        verb, text = match.group().strip().lower() or verb, text[match.end():]
    return text, verb


def _plain(text: str) -> str:
    text = re.sub(r"(\d+(?:\.\d+)?)\s*(?:°|degrees?\b|deg\b)", r"(\1*pi/180)", text)
    text = re.sub(r"(\d+(?:\.\d+)?)\s*%\s*of\b", r"(\1/100)*", text)
    text = re.sub(r"(?<=\d)\s*[xX]\s*(?=\d)", " * ", text)
    return re.sub(r"(?<=\d),(?=(?:\d{2},)*\d{3}\b)", "", text)


def read(question: str) -> Quick | None:
    text = " ".join(question.split())
    if not 0 < len(text) <= 300:
        return None
    text = re.sub(r"\s*(?:=\s*\?*|\?+|\.)\s*$", "", text)
    try:
        return _chemistry(text) or _maths(_plain(text))
    except (MathParseError, cmp.CannotCheck, ValueError, TypeError, AttributeError, RecursionError):
        return None


def _chemistry(text: str) -> Quick | None:
    if match := re.match(r"^(?:.{0,20}\b)?(?:molar|molecular) mass of\s+(\S+)$", text, re.IGNORECASE):
        chem.parse_formula(match[1])
        return Quick("chemistry", "Molar mass", [{"op": "molar_mass", "formula": match[1]}])
    asked = re.match(r"^balance\b(?: the)?(?: following)?(?: chemical)?(?: equations?)?\s*:?\s*", text, re.IGNORECASE)
    body = text[asked.end():] if asked else text
    if not asked and not re.search(r"->|→|⟶|⇌|=>|=", body):
        return None
    try:
        left, right = chem.read_equation(body)
        for _, name in left + right:
            chem.parse_formula(name)
    except MathParseError:
        return None
    if not asked and "=" in body and not re.search(r"\d|[a-z]", body):
        return None  # F = MA is a formula, not a reaction
    return Quick("chemistry", "Balancing equations", [{"op": "balance", "equation": body}])


def _maths(text: str) -> Quick | None:
    if re.search(r"\b(?:sin|cos|tan|cot|sec|cosec|csc)\s*\(?\s*\d{2,}\s*\)?(?!\s*[a-z*])", text):
        return None  # sin 30 almost always means degrees, but the text does not say so
    if match := _LIMIT.match(_strip(text)[0]):
        parse(match[3])
        parse(match[2])
        return Quick("maths", "Limits", [{"op": "limit", "expr": match[3], "var": match[1], "point": match[2]}])
    if match := re.match(r"^(?:please\s+|find\s+|what is\s+)?(?:the\s+)?(?:differentiate|derivative of)\s+(.+)$", text, re.I):
        return _calculus("differentiate", "Differentiation", match[1])
    if match := re.match(r"^(?:please\s+|find\s+|what is\s+)?(?:the\s+)?(?:integrate|integral of)\s+(.+)$", text, re.I):
        body = match[1]
        bounds = re.search(r"\s+from\s+(\S+)\s+to\s+(\S+)\s*$", body, re.IGNORECASE)
        step = _calculus("integrate", "Integration", re.sub(r"\s*d([a-z])$", r" wrt \1", body[:bounds.start()] if bounds else body))
        if step and bounds:
            step.plan[0].update(lower=bounds[1], upper=bounds[2])
        return step
    if match := re.match(r"^(simplify|factori[sz]e|factor|expand)\b(?: the expression)?\s*:?\s*(.+)$", text, re.I):
        verb = match[1].lower()
        form = "factor" if verb.startswith("factor") else "expand" if verb == "expand" else ""
        parse(match[2])
        return Quick("maths", "Algebra", [{"op": "evaluate", "expr": match[2], "form": form}])

    body, _ = _strip(text)
    if has_relation(body) and re.search(r"[<>=≤≥]", body):
        return _relation(body)
    node = parse(body)
    if node[0] == "int":
        _, inner, var, lower, upper = node
        step = {"op": "integrate", "expr": _show(to_sympy(inner)), "var": var}
        if lower is not None:
            step |= {"lower": _show(to_sympy(lower)), "upper": _show(to_sympy(upper))}
        return Quick("maths", "Integration", [step])
    if node[0] in {"num", "sym"}:
        return None  # nothing is asked
    if to_sympy(node).free_symbols and node[0] != "deriv":
        return None
    return Quick("maths", "Differentiation" if node[0] == "deriv" else "Arithmetic", [{"op": "evaluate", "expr": body}])


def _calculus(op: str, topic: str, body: str) -> Quick | None:
    var = _WRT.search(body)
    body = body[:var.start()] if var else body
    body = re.sub(r"^\s*(?:y|[fg]\s*\(\s*[a-z]\s*\))\s*=", "", body)
    names = sorted(map(str, parse_sympy(body).free_symbols))
    if not var and len(names) != 1:
        return None
    return Quick("maths", topic, [{"op": op, "expr": body.strip(), "var": var[1] if var else names[0]}])


def _relation(body: str) -> Quick | None:
    line = parse_relation_line(body)
    if len(line.branches) != 1:
        return None
    relations = line.branches[0]
    names = sorted({str(s) for r in relations for side in (r.left, r.right) for s in to_sympy(side).free_symbols})
    if not names or any(r.op != "=" for r in relations):
        if len(names) == 1:
            return Quick("maths", "Inequalities", [{"op": "inequality", "expr": body, "var": names[0]}])
        return None
    if len(names) != len(relations):
        return None
    if any(to_sympy(side).has(*cmp.PERIODIC) for r in relations for side in (r.left, r.right)):
        return None  # infinitely many answers: the question must say which are wanted
    return Quick("maths", "Equations", [{"op": "solve", "equations": [body], "unknowns": names}])


# --- hints and steps from templates ------------------------------------------------


def starting_line(plan: list[dict]) -> tuple[str, str] | None:
    """The first line and task for "Check my working", when the plan is one maths step."""
    if len(plan) != 1:
        return None
    step = plan[0]
    op, expr, var = step.get("op"), str(step.get("expr") or ""), step.get("var") or "x"
    try:
        if op == "solve" and len(step.get("equations") or []) == 1 and not step.get("report"):
            line = str(step["equations"][0])
            parse_relation_line(line)
            return line, "solve"
        if op == "inequality" and not step.get("pick"):
            parse_relation_line(expr)
            return expr, "solve"
        parse(expr)
        if op == "differentiate" and int(step.get("order") or 1) == 1 and step.get("at") in (None, ""):
            return f"y = {expr}", "differentiate"
        if op == "integrate":
            low, high = (t if re.fullmatch(r"\d+|pi|[a-z]", t) else f"({t})"
                         for t in (str(step.get("lower")), str(step.get("upper"))))
            bounds = f"_{low}^{high}" if step.get("lower") not in (None, "") else ""
            return f"∫{bounds} ({expr}) d{var}", "integrate"
        if op == "evaluate":
            return expr, "simplify"
    except (MathParseError, ValueError):
        pass
    return None


def basic_lesson(plan: list[dict]) -> dict:
    """Hints and steps without a language model. Runs in a maths worker."""
    step = plan[0]
    result = run_plan(plan)
    writer = {"solve": _solve_steps, "evaluate": _evaluate_steps, "balance": _balance_steps,
              "molar_mass": _mass_steps}.get(step["op"], _general_steps)
    hints, steps, trap = writer(step, result)
    source = str(step.get("expr") or "") + "".join(map(str, step.get("equations") or []))
    return {"answer": decimals(_final(step, result), source), "hints": hints, "trap": trap, "practice": None,
            "steps": [{"text": decimals(t, source), "why": decimals(w, source)} for t, w in steps]}


def decimals(text: str, source: str) -> str:
    """A question written with decimals gets decimals back: 3/10 becomes 0.3."""
    if not re.search(r"\d\.\d", source):
        return text

    def swap(match: re.Match) -> str:
        value = sp.Rational(match.group())
        short = f"{float(value):.6f}".rstrip("0").rstrip(".")
        return short if sp.Rational(short) == value else match.group()

    return re.sub(r"(?<![\w.])\d+/\d+(?![\w.])", swap, text)


def _final(step: dict, result) -> str:
    names = step.get("unknowns") or []
    if step["op"] == "solve" and result.value == []:
        return "no real solution"
    if step["op"] == "solve" and isinstance(result.value, list) and result.value:
        if len(names) == 1:
            return " or ".join(f"{names[0]} = {_show(v)}" for v in result.value)
        return " or ".join(", ".join(f"{n} = {_show(v)}" for n, v in zip(names, row)) for row in result.value)
    return result.text


def _solve_steps(step, result):
    text, names = step["equations"][0], step["unknowns"]
    if len(names) > 1:
        return (["Can you make one letter disappear?", "Get one letter alone, or add or subtract the equations.",
                 "Put the value you find back into the other equation."],
                [(f"Start with {text}", "There are as many equations as unknown letters, so one answer can be found."),
                 (f"Solving them together gives {_final(step, result)}", "Both equations must be true at the same time."),
                 ("Put the values back into each equation", "Every equation holds, so the answer is right.")],
                "Check the answer in both equations, not only in one.")
    x, relation = symbol(names[0]), parse_relation_line(text).branches[0][0]
    f = sp.expand(to_sympy(relation.left) - to_sympy(relation.right))
    answers = _final(step, result)
    check = [_substituted(relation, x, v) for v in result.value[:2]]
    checked = [(f"Check: {c}", "Putting the answer back into the question must make it true.") for c in check if c]
    degree = sp.degree(f, x) if f.is_polynomial(x) else None
    if degree == 1:
        a, b = f.coeff(x, 1), f.coeff(x, 0)
        steps = [(f"Bring the {names[0]} terms to one side and the numbers to the other: {_show(a * x)} = {_show(-b)}",
                  "Doing the same thing to both sides keeps them equal.")]
        if a != 1:
            steps.append((f"Divide both sides by {_show(a)}: {answers}", f"This leaves {names[0]} alone."))
        return (["Which letter do you want alone? What is with it?", "Undo the adding and subtracting first.",
                 "Then undo the multiplying or dividing."], steps + checked,
                "When a term moves to the other side, its sign changes.")
    if degree == 2:
        steps = [(f"Bring everything to one side: {_show(f)} = 0", "A quadratic is solved with 0 on one side.")]
        factored = sp.factor(f)
        a, b, c = f.coeff(x, 2), f.coeff(x, 1), f.coeff(x, 0)
        disc = b**2 - 4 * a * c
        if not isinstance(factored, sp.Add) and all(v.is_rational for v in result.value) and result.value:
            steps += [(f"Factorise: {_show(factored)} = 0", "Look for two numbers that multiply and add to the right values."),
                      (f"So {answers}", "If a product is 0, one of its factors must be 0.")]
        else:
            steps.append((f"Find the discriminant: b^2 - 4ac = {_show(disc)}", "It tells you how many real answers there are."))
            steps.append((f"Use {names[0]} = (-b ± sqrt(b^2 - 4ac))/(2a): {answers}", "The formula works when factorising is hard.")
                         if result.value else ("It is negative, so there is no real solution",
                                               "No real number has a negative square."))
        return (["What kind of equation is this? What is the highest power?", "Get 0 on one side first.",
                 "Try to factorise. If you cannot, use the quadratic formula."], steps + checked,
                "Do not divide both sides by the letter. You would lose an answer.")
    return (["What is the outermost thing done to the letter?", "Undo it on both sides.",
             "Test every answer in the question."],
            [(f"Start with {text}", "Undo one operation at a time, on both sides."), (f"This gives {answers}", "")] + checked,
            "Squaring or using logs can add false answers, so test each one.")


def _substituted(relation, x, value) -> str | None:
    left, right = (to_sympy(side).subs(x, value) for side in (relation.left, relation.right))
    if len(_show(value)) > 12:
        return None
    return f"with {x} = {_show(value)}, the left side is {_show(sp.simplify(left))} and the right side is {_show(sp.simplify(right))}"


_REASONS = {"add": "Add and subtract last, from left to right.", "mul": "Multiply and divide before adding or subtracting.",
            "pow": "Powers come before multiplying.", "div": "Multiply and divide before adding or subtracting.",
            "fn": "Work out the function next."}


def _evaluate_steps(step, result):
    general = _general_steps(step, result)
    node = parse(step["expr"])
    if step.get("form") or to_sympy(node).free_symbols:
        return general
    steps: list[tuple[str, str]] = []

    def value(n):
        kind = n[0]
        if kind in {"num", "sym", "raw"}:
            return to_sympy(n)
        if kind == "neg":
            return -value(n[1])
        if kind in {"add", "mul"}:
            total = value(n[1][0])
            for part in n[1][1:]:
                minus = kind == "add" and part[0] == "neg"
                other = value(part[1] if minus else part)
                new = (total - other if minus else total + other) if kind == "add" else total * other
                sign = "-" if minus else "+" if kind == "add" else "×"
                steps.append((f"{_bracket(total)} {sign} {_bracket(other)} = {_show(new)}",
                              _split_product(total, other) if kind == "mul" else _REASONS[kind]))
                total = new
            return total
        if kind in {"div", "pow"}:
            a, b = value(n[1]), value(n[2])
            new = a / b if kind == "div" else a**b
            if kind == "pow" or not (a.is_Integer and b.is_Integer and not new.is_Integer and sp.igcd(a, b) == 1):
                steps.append((f"{_bracket(a)}{' ÷ ' if kind == 'div' else '^'}{_bracket(b)} = {_show(new)}", _REASONS[kind]))
            return new
        inner = value(n[2]) if kind == "fn" else None
        new = to_sympy(("fn", n[1], ("raw", inner))) if kind == "fn" else to_sympy(n)
        steps.append((f"{n[1]}({_show(inner)}) = {_show(new)}" if kind == "fn" else f"This part is {_show(new)}", _REASONS["fn"]))
        return new

    value(node)
    if not 0 < len(steps) <= 8:
        return general
    return (["What has to be done first?", "Order: brackets, powers, multiply and divide, then add and subtract.",
             f"The first piece is {steps[0][0].split(' = ')[0]}."],
            steps if len(steps) > 1 or steps[0][1].startswith("Split") else [(steps[0][0], "")], "Follow the order of operations, not left to right.")


def _split_product(a, b) -> str:
    if a.is_Integer and b.is_Integer and 10 < b < 100 and b % 10 and 0 < a < 10000:
        tens, ones = b // 10 * 10, b % 10
        return f"Split {b} into {tens} + {ones}: {a} × {tens} = {a * tens} and {a} × {ones} = {a * ones}."
    return _REASONS["mul"]


def _bracket(value) -> str:
    text = _show(value)
    return f"({text})" if text.startswith("-") or " " in text else text


def _balance_steps(step, result):
    left, right = chem.balance(step["equation"])
    before = [chem.atom_count([(1, name) for _, name in side])[0] for side in (left, right)]
    after = chem.atom_count(left)[0]
    counts = "; ".join(f"{e}: {before[0][e]} and {before[1][e]}" for e in sorted(after))
    return (["Count the atoms of each element on both sides. Which do not match?",
             "Change only the big numbers in front, never the small numbers inside a formula.",
             "Start with an element that is in only one substance on each side."],
            [(f"Count the atoms on the left and right with one of each substance. {counts}", "Atoms are never made or lost in a reaction."),
             (f"Put numbers in front until they match: {result.text}", "These are the smallest whole numbers that work."),
             ("Check, on both sides: " + ", ".join(f"{e} {n}" for e, n in sorted(after.items())), "Every element now has the same count.")],
            "Changing a small number changes the substance. H2O2 is not water.")


def _mass_steps(step, result):
    atoms, _ = chem.parse_formula(step["formula"])
    parts = " + ".join(f"{n} * {chem.MASSES[e]}" for e, n in atoms.items())
    return (["How many atoms of each element are in the formula?", "Look up each atomic mass.", "Multiply, then add."],
            [("Count the atoms: " + ", ".join(f"{e} {n}" for e, n in atoms.items()), "A number after a bracket multiplies everything inside."),
             (f"Multiply by the atomic masses and add: {parts}", "Each atom adds its own mass."),
             (f"The total is {result.text}", "One mole has this mass in grams.")],
            "Do not forget the number outside a bracket.")


_GENERAL = {
    "differentiate": (["Which rule fits: power, product, quotient or chain?", "Split it into smaller pieces.",
                       "Differentiate each piece and join them with the rule."], "Do not forget the inner derivative."),
    "integrate": (["What would you differentiate to get this?", "Can you split it or substitute?",
                   "Differentiate your answer to test it."], "An integral without limits needs + C."),
    "limit": (["What happens when you put the value in?", "If you get 0/0, factorise or use a known limit.",
               "Cancel, then put the value in again."], "0/0 is not an answer. It means there is more to do."),
    "inequality": (["Find where the two sides are equal.", "Those points cut the number line into pieces.",
                    "Test one number from each piece."], "Multiplying by a negative number turns the sign around."),
    "evaluate": (["Is there a common factor, or a pattern you know?", "Do one small change at a time.",
                  "Put a number in both forms to test it."], "Both forms must be equal for every value."),
}


def _general_steps(step, result):
    hints, trap = _GENERAL.get(step["op"], _GENERAL["evaluate"])
    start = starting_line([step])
    return hints, [(f"Start with {start[0] if start else step.get('expr')}", ""), (
        f"This gives {result.text}", "A second method gives the same result." if result.verified else "")], trap
