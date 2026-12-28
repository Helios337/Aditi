"""Find the first line of working where the maths stops being true.

Maths decides whether a step holds; no language model is involved. When a step
cannot be decided, it is reported as "unchecked" and never as right or wrong.
"""

import re
import time

import sympy as sp

from app.mathcore import compare as cmp
from app.mathcore.compare import CannotCheck
from app.mathcore.lines import (
    FLIP,
    Line,
    Relation,
    clean,
    has_relation,
    parse_relation_line,
    parse_value_line,
)
from app.mathcore.misconceptions import CATALOGUE, relation_rewrites, rewrites
from app.mathcore.parser import MathParseError, normalize, symbol, to_sympy

MAX_LINES = 20
DIAGNOSIS_SECONDS = 4.0
TASKS = ("auto", "solve", "simplify", "differentiate", "integrate")


class Step(dict):
    """One line of the report. A dict, so it can cross a process boundary as is."""


def _step(n: int, text: str, status: str, note: str = "", method: str = "") -> Step:
    return Step(n=n, text=text, status=status, note=note, method=method)


def detect_task(lines: list[str]) -> str:
    first = normalize(clean(lines[0]))
    if "∫" in first and not re.search(r"∫\s*_", first):
        return "integrate"
    if any(re.match(r"\s*(d[a-z]\s*/\s*d[a-z]|[a-zA-Z]\s*')[^=]*=", normalize(clean(x))) for x in lines[1:]) \
            and not re.match(r"\s*(d[a-z]\s*/\s*d[a-z]|[a-zA-Z]\s*')", first):
        return "differentiate"
    return "solve" if has_relation(lines[0]) else "simplify"


def check_working(lines: list[str], task: str = "auto") -> dict:
    lines = [line for line in lines if line.strip()][:MAX_LINES]
    if len(lines) < 2:
        raise MathParseError("Write the question on the first line and at least one line of working")
    if task not in TASKS:
        raise MathParseError("Unknown task")
    if task == "auto":
        task = detect_task(lines)
    report = _check_relations(lines) if task == "solve" else _check_values(lines, task)
    report["task"] = task
    wrong = next((s for s in report["steps"] if s["status"] == "wrong"), None)
    report["first_wrong"] = wrong["n"] if wrong else None
    unclear = any(s["status"] in {"unchecked", "unreadable"} for s in report["steps"])
    report["verdict"] = "wrong" if wrong else "unclear" if unclear else "correct"
    mistake = report.get("misconception")
    report["misconception"] = CATALOGUE[mistake].__dict__ if mistake else None
    return report


# --- expressions, derivatives and integrals ---------------------------------------


def _check_values(lines: list[str], task: str) -> dict:
    steps: list[Step] = []
    witness = mistake = None
    first = parse_value_line(lines[0])
    node = first.chain[-1]
    steps.append(_step(1, lines[0], "start"))
    var = _main_variable(node)
    if task == "differentiate":
        node = ("deriv", node, str(var))
    if task == "integrate" and node[0] != "int":
        node = ("int", node, str(var), None, None)

    if task == "integrate":
        def value(n):
            return sp.diff(to_sympy(n), var)
    else:
        def value(n):
            return to_sympy(n)

    base, base_value = node, value(node)
    constant_seen = False
    for n, text in enumerate(lines[1:], start=2):
        try:
            line = parse_value_line(text)
            values = [value(piece) for piece in line.chain]
        except MathParseError as exc:
            steps.append(_step(n, text, "unreadable", str(exc)))
            continue
        constant_seen |= symbol("C") in set().union(*[to_sympy(p).free_symbols for p in line.chain])
        status, method, note = "ok", "algebra", ""
        for piece, new_value in zip(line.chain, values):
            extra = new_value.free_symbols - base_value.free_symbols - {symbol("C"), symbol("c")}
            integrals = to_sympy(piece).atoms(sp.Integral)
            if extra and (task == "integrate" or not integrals):
                status, note = "unchecked", "This line uses a new variable, so I compare the next line instead."
                break
            try:
                equal, seen, how = cmp.compare_expressions(base_value, new_value)
            except CannotCheck:
                status, note = "unchecked", "I could not compare this line safely."
                break
            method = "numeric" if how == "numeric" else method
            if not equal:
                status = "wrong"
                if mistake is None and witness is None:
                    witness = _value_witness(seen, task)
                    mistake = _diagnose_value(base, base_value, piece, new_value, value)
                base, base_value = piece, new_value
                break
            base, base_value = piece, new_value
        if status == "wrong" and any(s["status"] == "wrong" for s in steps):
            status, note = "wrong_again", "Another slip here. Fix the first one before this."
        steps.append(_step(n, text, status, note, method if status == "ok" else ""))
    _mark_followers(steps)
    return {"steps": steps, "witness": witness, "misconception": mistake, "finished": True,
            "missing_constant": task == "integrate" and not constant_seen}


def _main_variable(node) -> sp.Symbol:
    if node[0] == "int":
        return symbol(node[2])
    free = sorted((s for s in to_sympy(node).free_symbols if str(s) not in {"C", "c"}), key=str)
    return symbol("x") if symbol("x") in free or not free else free[-1]


def _value_witness(seen: dict | None, task: str) -> str | None:
    if not seen:
        return None
    at = ", ".join(f"{k} = {v}" for k, v in seen["at"].items())
    if not at:
        return f"The line before is worth {seen['before']}, but this line is worth {seen['after']}."
    if task == "integrate":
        return (f"Differentiate this line and put {at}: you get {seen['after']}. "
                f"The integrand is {seen['before']} there.")
    return f"Put {at}: the line before gives {seen['before']}, but this line gives {seen['after']}."


def _same_value(a: sp.Expr, b: sp.Expr) -> bool:
    try:
        return cmp.compare_expressions(a, b)[0]
    except (CannotCheck, MathParseError, TypeError, ValueError):
        return False


def _term_strings(node) -> set[str]:
    terms = node[1] if node[0] == "add" else [node]
    return {sp.sstr(to_sympy(t)) for t in terms}


def _closest(matches: list[tuple[str, list]], written: list) -> str | None:
    """Two mistakes can give the same total. Prefer the one that writes the same terms."""
    if not matches:
        return None
    target = set().union(*[_term_strings(n) for n in written])
    return max(matches, key=lambda m: len(target & set().union(*[_term_strings(n) for n in m[1]])))[0]


def _diagnose_value(before, before_value, after, after_value, value) -> str | None:
    if before[0] == "int" and before[3] is not None:
        for i in to_sympy(after).atoms(sp.Integral):
            if len(i.limits[0]) == 3 and str(i.limits[0][0]) != before[2] and \
                    i.limits[0][1:] == (to_sympy(before[3]), to_sympy(before[4])):
                return "limits_unchanged"
    deadline = time.monotonic() + DIAGNOSIS_SECONDS
    matches: list[tuple[str, list]] = []
    for mistake, candidate in rewrites(before):
        if time.monotonic() > deadline:
            break
        try:
            wrong = value(candidate)
        except (MathParseError, TypeError, ValueError, sp.PolynomialError, NotImplementedError):
            continue
        if _same_value(wrong, after_value) and not _same_value(wrong, before_value):
            if mistake != "fraction_add" or sp.simplify(wrong) != 0:
                matches.append((mistake, [candidate]))
    if matches:
        return _closest(matches, [after])
    if _same_value(-before_value, after_value):
        return "sign_slip"
    return _coefficient_slip(before_value, after_value, scale=False)


def _coefficient_slip(a: sp.Expr, b: sp.Expr, scale: bool) -> str | None:
    """Exactly one coefficient differs: an accuracy slip and not a wrong idea."""
    symbols = sorted(a.free_symbols | b.free_symbols, key=str)
    if not symbols:
        return "arithmetic_slip" if a.is_rational and b.is_rational else None
    try:
        p, q = sp.Poly(sp.expand(a), *symbols), sp.Poly(sp.expand(b), *symbols)
    except sp.PolynomialError:
        return None
    if p.is_zero or q.is_zero or p.total_degree() != q.total_degree():
        return None
    if scale:
        p, q = p.monic(), q.monic()
    monomials = set(p.monoms()) | set(q.monoms())
    different = [m for m in monomials if p.coeff_monomial(m) != q.coeff_monomial(m)]
    if len(different) != 1 or len(monomials) < 2:
        return None
    x, y = p.coeff_monomial(different[0]), q.coeff_monomial(different[0])
    return "sign_slip" if x == -y else "arithmetic_slip" if x != 0 and y != 0 else None


# --- equations and inequalities ---------------------------------------------------


def _check_relations(lines: list[str]) -> dict:
    steps = [_step(1, lines[0], "start")]
    start = base = parse_relation_line(lines[0])
    witness = mistake = None
    unknowns = cmp.line_symbols(start)
    if not unknowns:
        raise MathParseError("The first line has no unknown to solve for")
    extra_from: int | None = None  # the line where roots that fail line 1 appeared
    last_read = 1
    for n, text in enumerate(lines[1:], start=2):
        try:
            line = parse_relation_line(text)
        except MathParseError as exc:
            steps.append(_step(n, text, "unreadable", str(exc)))
            continue
        new = cmp.line_symbols(line)
        if not new:
            steps.append(_check_arithmetic(n, text, line))
            continue
        if new - unknowns:
            steps.append(_step(n, text, "unchecked", "Side note with a new letter, so I compare the next line instead."))
            continue
        try:
            status, note, seen, method = _transition(start, base, line, unknowns)
        except CannotCheck as exc:
            steps.append(_step(n, text, "unchecked", f"I could not check this line: {exc}."))
            continue
        already_wrong = any(s["status"] == "wrong" for s in steps)
        if status == "wrong":
            if already_wrong:
                status, note = "wrong_again", "Another slip here. Fix the first one before this."
            else:
                witness, mistake = seen, _diagnose_relation(base, line, unknowns)
        if status == "extra":
            extra_from = extra_from or n
            status = "warn"
        elif status == "rejected":
            extra_from, status = None, "ok"
        steps.append(_step(n, text, status, note, method if status == "ok" else ""))
        last_read = n
        if status != "implied":
            base = line
        else:
            steps[-1]["status"] = "ok"
    finished = _is_answer(base)
    if extra_from and finished and not any(s["status"] == "wrong" for s in steps):
        culprit = steps[last_read - 1]
        culprit["status"], culprit["note"] = "wrong", "One of these values does not fit the first line."
        mistake, witness = "extraneous_root", _extra_witness(start, base, next(iter(unknowns)))
    _mark_followers(steps)
    return {"steps": steps, "witness": witness, "misconception": mistake, "finished": finished,
            "missing_constant": False}


def _check_arithmetic(n: int, text: str, line: Line) -> Step:
    if cmp.holds(line, {}):
        return _step(n, text, "ok", "Arithmetic is right.", "numeric")
    return _step(n, text, "unchecked", "This side calculation does not balance. Check it.")


def _is_answer(line: Line) -> bool:
    return all(r.left[0] == "sym" and not to_sympy(r.right).free_symbols or
               r.right[0] == "sym" and not to_sympy(r.left).free_symbols
               for b in line.branches for r in b)


def _same_equation(a: Line, b: Line) -> bool:
    """Both sides rearranged or multiplied by a number: L - R is proportional."""
    if len(a.branches) != 1 or len(b.branches) != 1 or len(a.branches[0]) != 1 or len(b.branches[0]) != 1:
        return False
    x, y = a.branches[0][0], b.branches[0][0]
    if x.op != "=" or y.op != "=":
        return False
    f = to_sympy(x.left) - to_sympy(x.right)
    g = to_sympy(y.left) - to_sympy(y.right)
    if f == 0 or g == 0:
        return f == g
    ratio = None
    checked = 0
    for values in cmp._assignments(sorted(f.free_symbols | g.free_symbols, key=str)):
        p, q = cmp.number(f.subs(values)), cmp.number(g.subs(values))
        if p is None or q is None:
            continue
        if abs(p) < 1e-12 or abs(q) < 1e-12:
            if abs(p - q) > 1e-9:
                return False
            continue
        if ratio is None:
            ratio = p / q
        elif not cmp.close(ratio, p / q):
            return False
        checked += 1
    return checked >= 3


def _transition(start: Line, a: Line, b: Line, unknowns: set) -> tuple[str, str, str | None, str]:
    """Compare two lines. Returns (status, note, witness, method)."""
    if _same_equation(a, b):
        return "ok", "", None, "algebra"
    if len(unknowns) > 1:
        return _system_transition(a, b, unknowns)
    var = next(iter(unknowns))
    if cmp.is_inequality(a) or cmp.is_inequality(b):
        lost, gained = cmp.compare_inequalities(a, b, var)
        if not lost and not gained:
            return "ok", "", None, "numeric"
        p, here, there = (gained[0], "this line", "the line before") if gained else (lost[0], "the line before", "this line")
        return "wrong", "", f"{var} = {sp.sstr(p)} fits {here}, but not {there}.", ""
    if cmp._is_periodic(a) or cmp._is_periodic(b):
        for root in cmp.scan_roots(b, var):
            if cmp.holds(a, {var: root}) is False:
                return "wrong", "", f"{var} ≈ {root:.3f} fits this line, but not the line before.", ""
        lost_roots = [x for x in cmp.scan_roots(a, var) if cmp.holds(b, {var: x}) is False]
        if any(_both_sides_zero(a, var, x) for x in lost_roots):
            root = next(x for x in lost_roots if _both_sides_zero(a, var, x))
            return "wrong", "", f"{var} ≈ {root:.3f} fits the line before, but this line has lost it.", ""
        if lost_roots:
            raise CannotCheck("it keeps only some of the solutions. Check the general solution")
        return "ok", "", None, "numeric"
    before, after = cmp.solutions(a, var), cmp.solutions(b, var)
    original = cmp.solutions(start, var)
    lost = [r for r in before if not cmp.contains(after, r)]
    gained = [r for r in after if not cmp.contains(before, r)]
    if not lost and not gained:
        return "ok", "", None, "algebra"
    if not gained and not any(cmp.contains(original, r) for r in lost):
        return "rejected", "False roots correctly rejected.", None, "algebra"
    if gained and not lost:
        return "extra", "This step can add values that do not fit the first line. Check them at the end.", None, ""
    if gained:
        return "wrong", "", f"{var} = {_show(gained[0])} fits this line, but not the line before.", ""
    return "wrong", "", f"{var} = {_show(lost[0])} fits the line before, but this line has lost it.", ""


def _both_sides_zero(line: Line, var, value) -> bool:
    """True when a common factor of both sides is zero here, so dividing by it loses the root."""
    r = line.branches[0][0]
    if to_sympy(r.left) == 0 or to_sympy(r.right) == 0:
        return False
    return all((v := cmp.real(to_sympy(s).subs(var, value))) is not None and abs(v) < 1e-6
               for s in (r.left, r.right))


def _show(value) -> str:
    text = sp.sstr(value)
    return text if len(text) <= 24 else f"{cmp.real(value):.4g}"


def _system_transition(a: Line, b: Line, unknowns: set) -> tuple[str, str, str | None, str]:
    symbols = sorted(unknowns, key=str)
    found: list[dict] = []
    for branch in a.branches:
        equations = [to_sympy(r.left) - to_sympy(r.right) for r in branch if r.op == "="]
        if len(equations) != len(branch):
            raise CannotCheck("inequalities in several unknowns are not supported")
        found += sp.solve(equations, symbols, dict=True)
    found = [s for s in found if all(cmp.real(v) is not None for v in s.values() if not v.free_symbols)]
    if not found:
        raise CannotCheck("no solutions to compare")
    free_values = (1, 2, 3)
    results = []
    for solution in found:
        free = [s for s in symbols if s not in solution or solution[s].free_symbols]
        free = sorted({s for v in solution.values() for s in v.free_symbols} | {s for s in symbols if s not in solution}, key=str)
        for k in free_values if free else (0,):
            chosen = {s: k + i for i, s in enumerate(free)}
            values = {**chosen, **{s: v.subs(chosen) for s, v in solution.items()}}
            results.append((values, cmp.holds(b, values)))
    bad = next((v for v, ok in results if ok is False), None)
    several = len(b.branches) > 1 or len(found) > 1
    if bad is None:
        return ("ok" if _is_answer(b) or len(b.branches[0]) >= len(a.branches[0]) else "implied"), "", None, "algebra"
    if several and any(ok for _, ok in results):
        raise CannotCheck("it covers only one of several cases")
    at = ", ".join(f"{s} = {_show(v)}" for s, v in sorted(bad.items(), key=lambda i: str(i[0])))
    return "wrong", "", f"{at} fits the line before, but not this line.", ""


def _extra_witness(start: Line, final: Line, var) -> str | None:
    for root in cmp.solutions(final, var):
        if not cmp.contains(cmp.solutions(start, var), root):
            return f"{var} = {_show(root)} does not fit the first line."
    return None


def _diagnose_relation(a: Line, b: Line, unknowns: set) -> str | None:
    if len(a.branches) != 1 or len(a.branches[0]) != 1:
        return _slip_between(a, b)
    r = a.branches[0][0]
    single = next(iter(unknowns)) if len(unknowns) == 1 else None
    inequality = cmp.is_inequality(a) or cmp.is_inequality(b)
    if single is not None and not inequality and not (cmp._is_periodic(a) or cmp._is_periodic(b)):
        before, after = cmp.solutions(a, single), cmp.solutions(b, single)
        lost = [x for x in before if not cmp.contains(after, x)]
        gained = [x for x in after if not cmp.contains(before, x)]
        zero_both = [x for x in lost if cmp.close(cmp.real(to_sympy(r.left).subs(single, x)) or 0.0, 0.0)
                     and cmp.close(cmp.real(to_sympy(r.right).subs(single, x)) or 0.0, 0.0)]
        if lost and not gained and zero_both == lost and to_sympy(r.right) != 0:
            return "lost_root_division"
        if lost and gained and len(before) == len(after) and all(cmp.contains(after, -x) for x in before):
            return "factor_sign"
        if lost and not gained and len(before) == 2 and _is_even_power(r):
            return "dropped_negative_root"
    if single is not None and not inequality and (cmp._is_periodic(a) or cmp._is_periodic(b)):
        lost = [x for x in cmp.scan_roots(a, single) if cmp.holds(b, {single: x}) is False]
        if any(_both_sides_zero(a, single, x) for x in lost):
            return "lost_root_division"
    if inequality:
        flipped = Line(b.text, [[Relation(q.left, FLIP[q.op], q.right) for q in branch] for branch in b.branches])
        if not any(cmp.compare_inequalities(a, flipped, single)):
            return "inequality_flip"
    deadline = time.monotonic() + DIAGNOSIS_SECONDS
    candidates, matches = [], []
    now = b.branches[0][0]
    moved = to_sympy(now.left) != to_sympy(r.left) and to_sympy(now.right) != to_sympy(r.right)
    for mistake, left, op, right in relation_rewrites(r.left, r.op, r.right):
        if mistake == "sign_transpose" and not moved:
            continue  # nothing crossed the equals sign
        candidate = Line("", [[Relation(left, op, right)]])
        try:
            if inequality:
                if not any(cmp.compare_inequalities(candidate, b, single)):
                    return mistake
            elif _same_equation(candidate, b) and not _same_equation(candidate, a):
                matches.append((mistake, [left, right]))
        except (MathParseError, CannotCheck, TypeError, ValueError):
            continue
        candidates.append((mistake, candidate))
        if time.monotonic() > deadline:
            break
    if matches:
        return _closest(matches, [now.left, now.right])
    # The student may have made the mistake and then simplified in the same line.
    if single is not None and not inequality:
        target = cmp.solutions(b, single)
        for mistake, candidate in candidates:
            if time.monotonic() > deadline or not target:
                break
            try:
                roots = cmp.solutions(candidate, single)
            except (CannotCheck, MathParseError, TypeError, ValueError, NotImplementedError):
                continue
            if len(roots) == len(target) and all(cmp.contains(roots, x) for x in target):
                return mistake
    return _slip_between(a, b)


def _is_even_power(r: Relation) -> bool:
    return any(s[0] == "pow" and s[2][0] == "num" and s[2][1].isdigit() and int(s[2][1]) % 2 == 0
               for s in (r.left, r.right)) or (r.left[0] == "add" and to_sympy(r.right) == 0)


def _slip_between(a: Line, b: Line) -> str | None:
    if any(len(x.branches) != 1 or len(x.branches[0]) != 1 for x in (a, b)):
        return None
    f, g = (to_sympy(x.branches[0][0].left) - to_sympy(x.branches[0][0].right) for x in (a, b))
    return _coefficient_slip(f, g, scale=True)


def _mark_followers(steps: list[Step]) -> None:
    """After the first mistake, say which later lines are still sound method."""
    broken = False
    for step in steps:
        if broken and step["status"] == "ok":
            step["status"] = "follows"
            step["note"] = "Right method, carried on from the mistake above."
        broken |= step["status"] == "wrong"
