"""Solve a problem from a plan of small, typed steps.

A plan comes from ``quick.py`` for typed maths, or from the language model for
questions in words. SymPy carries it out, and each
result is checked again by a different, numeric method. So "verified" means the
calculation is right. It cannot prove that the question was read correctly.
"""

import re
from dataclasses import dataclass, field

import mpmath
import sympy as sp

from app.mathcore import chemistry as chem
from app.mathcore import compare as cmp
from app.mathcore.answers import same_answer
from app.mathcore.integrals import exact_integral, quadrature
from app.mathcore.lines import Line, parse_relation_line
from app.mathcore.parser import MathParseError, parse_sympy, symbol, to_sympy
from app.mathcore.units import Quantity, evaluate_formula, parse_quantity

OPS = ("evaluate", "solve", "differentiate", "integrate", "limit", "sum", "maximum", "minimum",
       "inequality", "determinant", "formula", "balance", "molar_mass")
PICKS = ("all", "max", "min", "sum", "product", "count", "count_integers", "sum_integers")


class PlanError(ValueError):
    pass


@dataclass
class PlanResult:
    value: object = None  # a SymPy number or expression, a list of them, a Quantity, or a balanced equation
    text: str = ""
    verified: bool = False
    log: list[str] = field(default_factory=list)


class _Known(dict):
    """Earlier results: numbers as r_1, r_2 for SymPy, and quantities that keep their units."""

    def __init__(self):
        super().__init__()
        self.quantities: dict[str, Quantity] = {}


def run_plan(steps: list[dict]) -> PlanResult:
    if not 0 < len(steps) <= 8:
        raise PlanError("A plan needs 1 to 8 steps")
    known = _Known()
    log: list[str] = []
    all_checked = True
    value = None
    parts: list[str] = []  # a question with several parts labels the step that answers each
    for number, step in enumerate(steps, start=1):
        op = step.get("op")
        if op not in OPS:
            raise PlanError(f"Unknown operation: {op}")
        value, checked = _RUNNERS[op](step, known)
        value = _pick(value, step.get("pick") or "all")
        all_checked &= checked
        text = _show(value)
        if op == "inequality" and isinstance(value, sp.Set):
            text = re.sub(r"\bx\b", str(step.get("var") or "x"), text)
        log.append(f"Step {number} ({op}): {_describe(step)} → {text}"
                   + ("" if checked else " (not independently checked)"))
        if step.get("label"):
            parts.append(f"{re.sub(r'[^A-Za-z ]', '', str(step['label'])).strip()[:30] or 'part'} = {text}")
        if isinstance(value, Quantity):
            known.quantities[f"r_{number}"] = value
            known[symbol(f"r_{number}")] = value.number
        elif isinstance(value, sp.Basic) and not isinstance(value, sp.Set):
            known[symbol(f"r_{number}")] = value
    return PlanResult(value, ", ".join(parts) if len(parts) > 1 else text, all_checked, log)


def _describe(step: dict) -> str:
    body = (step.get("expr") or ", ".join(step.get("equations") or []) or step.get("equation")
            or step.get("formula") or str(step.get("matrix") or ""))
    extra = [f"{k} = {v}" for k, v in (step.get("values") or {}).items()]
    extra += [f"{k} = {step[k]}" for k in ("lower", "upper", "point", "at", "report") if step.get(k) not in (None, "")]
    return body + (f" [{', '.join(extra)}]" if extra else "")


def _show(value) -> str:
    if isinstance(value, list):
        return ", ".join(_show(v) for v in value) if value else "no solution"
    if isinstance(value, sp.Set):
        return _show_set(value)
    if not isinstance(value, sp.Basic):
        return str(value)
    if value.is_Float:
        return str(Quantity(value, (0,) * 6))
    text = sp.sstr(value, order="lex").replace("**", "^")
    text = re.sub(r"\bAbs\(([^()]*)\)", r"|\1|", re.sub(r"\bE\b", "e", text))
    text = re.sub(r"\bexp\(", "e^(", re.sub(r"\blog\(", "ln(", text))
    return re.sub(r"(?<![\w^.])(\d+)\*(?=[A-Za-z(])", r"\1", text).replace(")*(", ")(")  # 5x, not 5*x


def _show_set(value: sp.Set) -> str:
    if value == sp.S.EmptySet:
        return "no solution"
    if value == sp.S.Reals:
        return "every real number"
    parts = value.args if isinstance(value, sp.Union) else [value]
    out = []
    for part in sorted(parts, key=lambda p: float(p.inf)):
        if isinstance(part, sp.FiniteSet):
            out += [f"x = {_show(v)}" for v in part]
        elif part.inf == -sp.oo:
            out.append(f"x {'<' if part.right_open else '<='} {_show(part.sup)}")
        elif part.sup == sp.oo:
            out.append(f"x {'>' if part.left_open else '>='} {_show(part.inf)}")
        else:
            out.append(f"{_show(part.inf)} {'<' if part.left_open else '<='} x "
                       f"{'<' if part.right_open else '<='} {_show(part.sup)}")
    return " or ".join(out)


def _expr(step: dict, key: str, known: dict) -> sp.Expr:
    text = step.get(key)
    if text in (None, ""):
        raise PlanError(f"'{step.get('op')}' needs '{key}'")
    result = parse_sympy(str(text)).subs(known)
    if any(str(s).startswith("r_") for s in result.free_symbols):
        raise PlanError("A step uses a result that does not exist yet")
    return result


def _var(step: dict) -> sp.Symbol:
    name = str(step.get("var") or "x")
    value = parse_sympy(name)
    if not value.is_Symbol:
        raise PlanError(f"'{name}' is not a variable")
    return value


def _pick(value, how: str):
    if how not in PICKS:
        raise PlanError(f"Unknown pick: {how}")
    if how == "all":
        return value
    if isinstance(value, (Quantity, str)):
        raise PlanError(f"'{how}' cannot be used here")
    if isinstance(value, sp.Set):
        if how not in {"count_integers", "sum_integers"}:
            raise PlanError("Use count_integers or sum_integers with an inequality")
        integers = value.intersect(sp.S.Integers)
        if not isinstance(integers, (sp.FiniteSet, sp.Range)) and integers != sp.S.EmptySet:
            integers = sp.FiniteSet(*[k for k in range(-1000, 1001) if value.contains(k) == sp.true])
            if value.sup == sp.oo or value.inf == -sp.oo:
                raise PlanError("Infinitely many integers")
        members = list(integers)
        return sp.Integer(len(members)) if how == "count_integers" else sp.Add(*members)
    values = value if isinstance(value, list) else [value]
    if how == "count":
        return sp.Integer(len(values))
    if not values:
        raise PlanError("No solution to choose from")
    if how == "sum":
        return sp.simplify(sp.Add(*values))
    if how == "product":
        return sp.simplify(sp.Mul(*values))
    return (max if how == "max" else min)(values, key=lambda v: float(v))


# --- one function per operation; each returns (value, independently checked) -------


def _tidy(value: sp.Expr) -> sp.Expr:
    simple = sp.simplify(value)
    return simple if sp.count_ops(simple) <= sp.count_ops(value) else value


def _evaluate(step, known):
    raw = _expr(step, "expr", known)
    form = step.get("form")
    if form not in (None, "", "factor", "expand"):
        raise PlanError(f"Unknown form: {form}")
    value = {"factor": sp.factor, "expand": sp.expand}.get(form, _tidy)(raw.doit())
    if value.has(sp.Integral, sp.nan, sp.zoo):
        raise PlanError("This expression has no exact value")
    return value, cmp.compare_expressions(raw, value)[0]


def _solve(step, known):
    texts = step.get("equations") or ([step["expr"]] if step.get("expr") else [])
    if not texts:
        raise PlanError("'solve' needs 'equations'")
    line = Line("", [[r for t in texts for r in parse_relation_line(str(t)).branches[0]]])
    equations = [(to_sympy(r.left) - to_sympy(r.right)).subs(known) for r in line.branches[0] if r.op == "="]
    conditions = [r for r in line.branches[0] if r.op != "="]
    if equations and all(sp.simplify(f) == 0 for f in equations):
        raise PlanError("This is true for every value, so there is no single answer")
    names = step.get("unknowns") or [step.get("var") or "x"]
    unknowns = [parse_sympy(str(n)) for n in names]
    if not all(u.is_Symbol for u in unknowns):
        raise PlanError("Unknowns must be single letters")
    complete = True
    if len(unknowns) == 1 and len(equations) == 1:
        x, f = unknowns[0], equations[0]
        lower, upper = (_expr(step, k, known) if step.get(k) not in (None, "") else None for k in ("lower", "upper"))
        if lower is not None and upper is not None:
            region = sp.Interval(lower, upper, bool(step.get("open_left")), bool(step.get("open_right")))
            found = sp.solveset(f, x, region)
            if not isinstance(found, sp.FiniteSet):
                found = _finite(found, region)
            candidates = [{x: v} for v in found]
            complete = _count_matches(f, x, float(lower), float(upper), [c[x] for c in candidates])
        else:
            if f.has(*cmp.PERIODIC):
                raise PlanError("A trigonometric equation needs 'lower' and 'upper'")
            candidates = [{x: v} for v in sp.solve(f, x)]
            if f.free_symbols == {x} and not f.is_polynomial(x):
                complete = _count_matches(f, x, -50.0, 50.0, [c[x] for c in candidates])
    else:
        candidates = sp.solve(equations, unknowns, dict=True)
        if any(v.free_symbols & set(unknowns) for c in candidates for v in c.values()) or \
                any(len(c) < len(unknowns) for c in candidates):
            raise PlanError("The system does not have a finite set of solutions")
    good = []
    for c in candidates:
        if any(cmp.real(v) is None for v in c.values()) and not step.get("complex"):
            if not any(v.free_symbols for v in c.values()):
                continue
        if any(not cmp.OPS[r.op](cmp.real(to_sympy(r.left).subs(known).subs(c)) or 0.0,
                                 cmp.real(to_sympy(r.right).subs(known).subs(c)) or 0.0) for r in conditions):
            continue
        good.append(c)
    checked = complete and all(
        all((v := cmp.number(f.subs(c))) is not None and abs(v) < 1e-8 for f in equations)
        for c in good if not any(v.free_symbols for v in c.values()))
    if step.get("report"):
        target = _expr(step, "report", known)
        values = [_tidy(target.subs(c)) for c in good]
    elif len(unknowns) == 1:
        values = [_tidy(c[unknowns[0]]) for c in good]
    else:
        return [sp.Tuple(*[_tidy(c[u]) for u in unknowns]) for c in good], checked
    distinct: list = []
    for v in values:
        if not any(sp.simplify(v - w) == 0 for w in distinct):
            distinct.append(v)
    return sorted(distinct, key=lambda v: (cmp.real(v) is None, cmp.real(v) or 0.0)), checked


def _finite(found: sp.Set, region: sp.Interval) -> sp.FiniteSet:
    if isinstance(found, sp.Union) and all(isinstance(a, sp.FiniteSet) for a in found.args):
        return sp.FiniteSet(*[v for a in found.args for v in a])
    if found == sp.S.EmptySet:
        return sp.FiniteSet()
    raise PlanError("Could not list every solution")


def _count_matches(f, x, lower: float, upper: float, roots: list) -> bool:
    """A sign-change scan must not find a root that SymPy missed."""
    g = sp.lambdify(x, f, "math")
    previous = None
    known = [cmp.real(r) for r in roots]
    width = (upper - lower) / 2000
    for k in range(2001):
        point = lower + k * width
        try:
            value = g(point)
        except (ValueError, ZeroDivisionError, OverflowError):
            previous = None
            continue
        if previous is not None and previous * value < 0 and abs(value - previous) < 1 and \
                not any(abs(point - r) <= 2 * width for r in known if r is not None):
            return False
        previous = value
    return True


def _differentiate(step, known):
    f, x = _expr(step, "expr", known), _var(step)
    order = int(step.get("order") or 1)
    if not 1 <= order <= 5:
        raise PlanError("Derivative order must be 1 to 5")
    result = sp.diff(f, x, order)
    if step.get("at") not in (None, ""):
        at = _expr(step, "at", known)
        value = _tidy(result.subs(x, at))
        if f.free_symbols <= {x}:
            exact = cmp.real(value)
            numeric = mpmath.diff(sp.lambdify(x, f, "mpmath"), mpmath.mpf(sp.N(at, 20)), order)
            return value, exact is not None and cmp.close(exact, float(mpmath.re(numeric)), 1e-6)
        return value, False
    checked = f.free_symbols <= {x} and _numeric_derivative_ok(f, result, x, order)
    return _tidy(result), checked


def _numeric_derivative_ok(f, derivative, x, order: int) -> bool:
    g, hits = sp.lambdify(x, f, "mpmath"), 0
    for point in (0.3, 0.7, 1.3, 2.1, -0.6):
        exact = cmp.real(derivative.subs(x, sp.Float(point, 20)))
        if exact is None:
            continue
        numeric = mpmath.diff(g, mpmath.mpf(point), order)
        if not cmp.close(exact, float(mpmath.re(numeric)), 1e-6):
            return False
        hits += 1
    return hits >= 2


def _integrate(step, known):
    f, x = _expr(step, "expr", known), _var(step)
    if step.get("lower") in (None, ""):
        result = sp.integrate(f, x)
        if result.has(sp.Integral):
            raise PlanError("No elementary integral found")
        return result, cmp.compare_expressions(sp.diff(result, x), f)[0]
    lower, upper = _expr(step, "lower", known), _expr(step, "upper", known)
    numeric = quadrature(f, x, lower, upper) if f.free_symbols <= {x} else None
    exact = exact_integral(f, x, lower, upper)
    if exact is not None and numeric is not None:
        value = cmp.real(exact)
        if value is not None and cmp.close(value, numeric, 1e-7):
            return _tidy(exact), True
        exact = None  # SymPy and the numeric integral disagree: trust neither form blindly
    if exact is not None:
        return _tidy(exact), False
    if numeric is None:
        raise PlanError("This integral could not be evaluated")
    named = _recognise(numeric)
    return (named, True) if named is not None else (sp.Float(numeric, 10), False)


def _recognise(value: float):
    """Match a numeric integral to a simple exact form, such as pi/4."""
    found = sp.nsimplify(value, [sp.pi, sp.log(2)], tolerance=1e-12)
    small = all(abs(n.p) <= 1000 and n.q <= 1000 for n in found.atoms(sp.Rational))
    return found if small and sp.count_ops(found) <= 6 and cmp.close(float(found), value, 1e-11) else None


def _limit(step, known):
    f, x, point = _expr(step, "expr", known), _var(step), _expr(step, "point", known)
    side = {"left": "-", "right": "+"}.get(str(step.get("direction")), "+-")
    if point in (sp.oo, -sp.oo):
        value = sp.limit(f, x, point)
    else:
        try:
            value = sp.limit(f, x, point, side)
        except ValueError as exc:
            raise PlanError("The two one-sided limits differ, so the limit does not exist") from exc
    if isinstance(value, sp.Limit) or value.has(sp.AccumBounds, sp.nan):
        raise PlanError("The limit does not exist or could not be found")
    if f.free_symbols != {x}:
        return _tidy(value), False
    return _tidy(value), _numeric_limit_ok(f, x, point, side, value)


def _numeric_limit_ok(f, x, point, side: str, value) -> bool:
    with mpmath.workdps(60):
        g = sp.lambdify(x, f, "mpmath")
        signs = {"+": [1], "-": [-1], "+-": [1, -1]}[side]
        for sign in signs:
            for near in (mpmath.mpf("1e-9"), mpmath.mpf("1e-12")):
                if point.is_finite:
                    at = mpmath.mpf(sp.N(point, 60)) + sign * near
                else:
                    at = (1 if point == sp.oo else -1) * mpmath.mpf("1e7") * (1 if near < 1e-10 else 10)
                try:
                    seen = mpmath.re(g(at))
                except (ValueError, ZeroDivisionError, ArithmeticError):
                    return False
                if value in (sp.oo, -sp.oo):
                    if seen * (1 if value == sp.oo else -1) < 1e3:
                        return False
                elif abs(seen - mpmath.mpf(sp.N(value, 60))) > 1e-4 * max(1, abs(seen)):
                    return False
            if not point.is_finite:
                break
    return True


def _sum(step, known):
    f, k = _expr(step, "expr", known), _var(step)
    lower, upper = _expr(step, "lower", known), _expr(step, "upper", known)
    index = sp.Symbol(str(k), integer=True)
    value = _tidy(sp.summation(f.subs(k, index), (index, lower, upper)))
    if value.has(sp.Sum):
        raise PlanError("No closed form found for this sum")
    if value.free_symbols or not lower.is_integer:
        return value.subs(index, k), False
    if upper == sp.oo:
        numeric = mpmath.nsum(sp.lambdify(k, f, "mpmath"), [int(lower), mpmath.inf])
        return value, cmp.close(float(sp.N(value)), float(numeric), 1e-7)
    if upper.is_integer and upper - lower <= 5000:
        g = sp.lambdify(k, f, "mpmath")
        numeric = mpmath.fsum(g(mpmath.mpf(i)) for i in range(int(lower), int(upper) + 1))
        return value, cmp.close(float(sp.N(value)), float(numeric), 1e-9)
    return value, False


def _extremum(step, known, largest: bool):
    f, x = _expr(step, "expr", known), _var(step)
    if f.free_symbols - {x}:
        raise PlanError("The function has more than one variable")
    lower = _expr(step, "lower", known) if step.get("lower") not in (None, "") else -sp.oo
    upper = _expr(step, "upper", known) if step.get("upper") not in (None, "") else sp.oo
    region = sp.Interval(lower, upper)
    points = sp.solveset(sp.diff(f, x), x, region)
    if not isinstance(points, sp.FiniteSet):
        points = [p for p in sp.solve(sp.diff(f, x), x) if cmp.real(p) is not None
                  and float(lower) <= cmp.real(p) <= float(upper)]
    corners = [p for a in f.atoms(sp.Abs) for p in sp.solve(a.args[0], x) if region.contains(p) == sp.true]
    ends = [p for p in (lower, upper) if p.is_finite]
    values = [(p, _tidy(f.subs(x, p))) for p in [*points, *corners, *ends]]
    values = [(p, v) for p, v in values if cmp.real(v) is not None]
    if not values:
        raise PlanError("No maximum or minimum found")
    choose = max if largest else min
    where, best = choose(values, key=lambda item: cmp.real(item[1]))
    g = sp.lambdify(x, f, "math")
    a, b = (float(lower) if lower.is_finite else -60.0), (float(upper) if upper.is_finite else 60.0)
    limit = cmp.real(best)
    for i in range(6001):
        try:
            value = g(a + (b - a) * i / 6000)
        except (ValueError, ZeroDivisionError, OverflowError):
            continue
        if isinstance(value, float) and ((value > limit + 1e-7) if largest else (value < limit - 1e-7)):
            raise PlanError("The function has no maximum or minimum here")
    return (where if step.get("report") == "where" else best), True


def _inequality(step, known):
    text = step.get("expr") or (step.get("equations") or [None])[0]
    if not text:
        raise PlanError("'inequality' needs 'expr'")
    line, x = parse_relation_line(str(text)), _var(step)
    result: sp.Set = sp.S.EmptySet
    for branch in line.branches:
        part: sp.Set = sp.S.Reals
        for r in branch:
            build = {"<": sp.Lt, ">": sp.Gt, "<=": sp.Le, ">=": sp.Ge, "=": sp.Eq}[r.op]
            relation = build(to_sympy(r.left).subs(known), to_sympy(r.right).subs(known))
            if relation in (sp.true, sp.false):
                part = part if relation == sp.true else sp.S.EmptySet
            else:
                part = part.intersect(sp.solve_univariate_inequality(relation, x, relational=False))
        result = result.union(part)
    checked = all((result.contains(p) == sp.true) == bool(cmp.holds(line, {**known, x: p}))
                  for p in cmp.INEQUALITY_GRID)
    return result, checked


def _determinant(step, known):
    rows = step.get("matrix")
    if not rows or len(rows) > 5 or any(len(r) != len(rows) for r in rows):
        raise PlanError("'determinant' needs a square matrix up to 5 by 5")
    matrix = sp.Matrix([[parse_sympy(str(c)).subs(known) for c in row] for row in rows])
    value = sp.factor(matrix.det(method="berkowitz"))
    return value, sp.simplify(value - matrix.det(method="laplace")) == 0


def _formula(step, known):
    values = {}
    for name, text in (step.get("values") or {}).items():
        text = str(text).strip()
        if text.startswith("r_") and text not in known.quantities:
            raise PlanError(f"{text} is not a result with a unit")
        values[name] = known.quantities.get(text) or parse_quantity(text)
    expr = str(step.get("expr") or "")
    for name in known.quantities:
        if re.search(rf"\b{name}\b", expr):
            values.setdefault(name, known.quantities[name])
    if not expr:
        raise PlanError("'formula' needs 'expr'")
    return evaluate_formula(expr.split("=")[-1], values, str(step.get("unit") or ""))


def _balance(step, known):
    left, right = chem.balance(str(step.get("equation") or step.get("expr") or ""))
    checked = chem.atom_count(left) == chem.atom_count(right)
    report = step.get("report")
    if report == "sum":
        return sp.Integer(sum(n for n, _ in left + right)), checked
    if report:
        found = [n for n, name in left + right if name == str(report).replace(" ", "")]
        if not found:
            raise PlanError(f"{report} is not in the equation")
        return sp.Integer(found[0]), checked
    return chem.write_equation(left, right), checked


def _molar_mass(step, known):
    return chem.molar_mass(str(step.get("formula") or step.get("expr") or "")), True


_RUNNERS = {
    "formula": _formula, "balance": _balance, "molar_mass": _molar_mass,
    "evaluate": _evaluate, "solve": _solve, "differentiate": _differentiate, "integrate": _integrate,
    "limit": _limit, "sum": _sum, "inequality": _inequality, "determinant": _determinant,
    "maximum": lambda s, k: _extremum(s, k, True), "minimum": lambda s, k: _extremum(s, k, False),
}


def match_option(value, options: dict[str, str]) -> tuple[str | None, bool]:
    """Return (option letter, whether the options could be compared)."""
    if isinstance(value, (Quantity, str)) or (isinstance(value, sp.Basic) and _have_units(options)):
        for tolerance in (0.003, 0.02):  # a close option must not hide the right one
            same = {k: same_answer(_show(value), str(v), tolerance) for k, v in options.items()}
            found = [k for k, v in same.items() if v]
            if len(found) == 1:
                return found[0], True
        return None, None not in same.values() and bool(same)
    readable, matches = 0, []
    for letter, text in options.items():
        try:
            wanted = [parse_sympy(p) for p in str(text).split(",")]
        except MathParseError:
            continue
        readable += 1
        mine = value if isinstance(value, list) else [value]
        try:
            same = len(mine) == len(wanted) and all(
                any(cmp.compare_expressions(m, w)[0] for w in wanted) for m in mine)
        except (cmp.CannotCheck, TypeError, AttributeError):
            same = False
        if same:
            matches.append(letter)
    return (matches[0] if len(matches) == 1 else None), readable == len(options) and readable > 0


def _have_units(options: dict[str, str]) -> bool:
    return bool(options) and all(re.match(r"^\s*[-+]?[\d./]+\s+[A-Za-z%]", str(v)) for v in options.values())
