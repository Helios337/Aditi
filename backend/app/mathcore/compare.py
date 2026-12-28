"""Decide whether two lines of working say the same thing.

A mismatch always comes with a witness: a number that fits one line and not the
other. An agreement is either proved by algebra or checked at many points.
"""

import itertools
import math

import sympy as sp

from app.mathcore.integrals import with_values
from app.mathcore.lines import Line, Relation
from app.mathcore.parser import to_sympy

# Small round numbers first, so a witness is easy to check by hand.
POINTS = [1, 2, 3, -1, -2, 4, 5, 0, sp.Rational(1, 2), 7, -3, sp.Rational(1, 3), 10, sp.Rational(-1, 2),
          sp.Rational(17, 10), sp.Rational(23, 100), sp.Rational(-13, 7)]
PERIODIC = (sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc)
OPS = {"<": lambda a, b: a < b, ">": lambda a, b: a > b,
       "<=": lambda a, b: a <= b + 1e-9, ">=": lambda a, b: a >= b - 1e-9,
       "=": lambda a, b: close(a, b)}


class CannotCheck(Exception):
    """The comparison cannot be decided honestly."""


def close(a, b, tol: float = 1e-8) -> bool:
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def number(expr) -> complex | None:
    """Numeric value, or None when it is undefined."""
    try:
        if expr.has(sp.Integral):
            expr = with_values(expr)
            if expr is None:
                return None
        value = complex(sp.N(expr, 20))
    except (TypeError, ValueError, ZeroDivisionError, OverflowError):
        return None
    if any(math.isnan(p) or math.isinf(p) for p in (value.real, value.imag)):
        return None
    return value


def real(expr) -> float | None:
    value = number(expr)
    return value.real if value is not None and abs(value.imag) < 1e-9 else None


def _assignments(symbols: list):
    if not symbols:
        return [{}]
    if len(symbols) == 1:
        return [{symbols[0]: p} for p in POINTS]
    shifted = [POINTS[k:] + POINTS[:k] for k in range(len(symbols))]
    return [dict(zip(symbols, values)) for values in zip(*shifted)]


def compare_expressions(a: sp.Expr, b: sp.Expr) -> tuple[bool, dict | None, str]:
    """Return (equal, witness, method)."""
    symbols = sorted(a.free_symbols | b.free_symbols, key=str)
    checked = 0
    for values in _assignments(symbols):
        left, right = number(a.subs(values)), number(b.subs(values))
        if left is None or right is None:
            continue
        # Skip points outside the real domain, e.g. log of a negative number.
        if (abs(left.imag) > 1e-9) != (abs(right.imag) > 1e-9):
            continue
        if not close(left, right):
            if abs(left.imag) > 1e-9:
                continue
            return False, {"at": {str(k): sp.sstr(v) for k, v in values.items()},
                           "before": show(left.real), "after": show(right.real)}, "numeric"
        checked += 1
    if checked < (1 if not symbols else 4):
        raise CannotCheck("not enough points in the domain")
    if a.has(sp.Integral) or b.has(sp.Integral):
        return True, None, "numeric"
    return True, None, "algebra" if sp.expand(a - b) == 0 or sp.simplify(a - b) == 0 else "numeric"


def show(value) -> str:
    value = float(value)
    return str(int(round(value))) if abs(value - round(value)) < 1e-9 else f"{value:.4g}"


# --- equations and inequalities ---------------------------------------------------


def line_symbols(line: Line) -> set:
    return {s for branch in line.branches for r in branch
            for side in (r.left, r.right) for s in to_sympy(side).free_symbols}


def holds(line: Line, values: dict) -> bool | None:
    """Is the line true at these values? None when it is undefined there."""
    undefined = False
    for branch in line.branches:
        result: bool | None = True
        for r in branch:
            left, right = real(to_sympy(r.left).subs(values)), real(to_sympy(r.right).subs(values))
            if left is None or right is None:
                result = None
                break
            if not OPS[r.op](left, right):
                result = False
                break
        if result:
            return True
        undefined |= result is None
    return None if undefined and len(line.branches) == 1 else False


def _is_periodic(line: Line) -> bool:
    return any(to_sympy(s).has(*PERIODIC) and to_sympy(s).free_symbols
               for b in line.branches for r in b for s in (r.left, r.right))


def _solve_relation(r: Relation, var) -> list:
    f = to_sympy(r.left) - to_sympy(r.right)
    if f == 0:
        raise CannotCheck("true for every value")
    if not f.free_symbols:
        return []
    numerator = sp.numer(sp.together(f))
    if numerator.is_polynomial(var) and sp.degree(numerator, var) > 4:
        poly = sp.Poly(numerator, var)
        roots = [*sp.roots(poly)] if len(sp.roots(poly)) else []
        found = roots if sum(sp.roots(poly).values()) == poly.degree() else poly.nroots(n=20)
    else:
        try:
            found = sp.solve(f, var)
        except NotImplementedError as exc:
            raise CannotCheck("equation is too hard to solve exactly") from exc
    return [s for s in found if real(s) is not None and _satisfies(r, var, s)]


def _satisfies(r: Relation, var, value) -> bool:
    left, right = number(to_sympy(r.left).subs(var, value)), number(to_sympy(r.right).subs(var, value))
    return left is not None and right is not None and abs(left.imag) < 1e-9 and close(left, right, 1e-7)


def solutions(line: Line, var) -> list:
    """Real solutions of a one-variable line of equations."""
    found: list = []
    for branch in line.branches:
        equations = [r for r in branch if r.op == "="]
        if not equations:
            raise CannotCheck("not an equation")
        for candidate in _solve_relation(equations[0], var):
            if all(OPS[r.op](real(to_sympy(r.left).subs(var, candidate)) or 0.0,
                             real(to_sympy(r.right).subs(var, candidate)) or 0.0) for r in branch):
                if not contains(found, candidate):
                    found.append(candidate)
    return found


def contains(values: list, candidate) -> bool:
    return any(close(real(v), real(candidate), 1e-7) for v in values)


def scan_roots(line: Line, var, limit: float = 6.5) -> list[float]:
    """Numeric roots of a periodic equation near zero, by sign changes."""
    roots: list[float] = []
    for branch in line.branches:
        r = branch[0]
        f = sp.lambdify(var, to_sympy(r.left) - to_sympy(r.right), "math")

        def value(x):
            try:
                return float(f(x))
            except (ValueError, ZeroDivisionError, OverflowError, TypeError):
                return math.nan

        steps = [-limit + k * 0.0371 for k in range(int(2 * limit / 0.0371) + 1)]
        for a, b in itertools.pairwise(steps):
            fa, fb = value(a), value(b)
            if math.isnan(fa) or math.isnan(fb) or fa * fb > 0:
                continue
            for _ in range(60):
                mid = (a + b) / 2
                if value(a) * value(mid) <= 0:
                    b = mid
                else:
                    a = mid
            if abs(value((a + b) / 2)) < 1e-6:  # not a jump across an asymptote
                roots.append((a + b) / 2)
    return roots


INEQUALITY_GRID = [0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7, 8, -8, 9, -9, 10, -10] + [
    sp.Rational(k, 4) for k in range(-60, 61) if k % 4] + [-100, 100, sp.Rational(1, 100), sp.Rational(-1, 100)]


def compare_inequalities(a: Line, b: Line, var) -> tuple[list, list]:
    """Points that satisfy only a, and only b."""
    lost, gained = [], []
    for p in INEQUALITY_GRID:
        in_a, in_b = bool(holds(a, {var: p})), bool(holds(b, {var: p}))
        if in_a and not in_b:
            lost.append(p)
        elif in_b and not in_a:
            gained.append(p)
    return lost, gained


def is_inequality(line: Line) -> bool:
    return any(r.op != "=" for b in line.branches for r in b)
