"""Definite integrals, taking care at corners and jumps such as |x - 1| and floor(x)."""

import math

import mpmath
import sympy as sp


def _ordered(lower, upper) -> tuple:
    return (lower, upper) if float(lower) <= float(upper) else (upper, lower)


def _breakpoints(f, x, lower, upper) -> list:
    """Points where |..|, floor and similar pieces change."""
    points: set = set()
    for piece in f.atoms(sp.Abs):
        found = sp.solveset(piece.args[0], x, sp.Interval(lower, upper)) if lower.is_finite and upper.is_finite else None
        if isinstance(found, sp.FiniteSet):
            points |= set(found)
    if f.has(sp.floor) and lower.is_finite and upper.is_finite:
        for piece in f.atoms(sp.floor):
            g = piece.args[0]
            ends = sorted((float(g.subs(x, lower)), float(g.subs(x, upper))))
            for k in range(math.ceil(ends[0]), math.floor(ends[1]) + 1):
                found = sp.solveset(g - k, x, sp.Interval(lower, upper))
                if isinstance(found, sp.FiniteSet):
                    points |= set(found)
    return sorted({lower, upper} | points, key=lambda p: float(sp.N(p)))


def quadrature(f, x, lower, upper) -> float | None:
    try:
        g = sp.lambdify(x, f, "mpmath")
        if lower.is_finite and upper.is_finite:
            sign = 1 if float(lower) <= float(upper) else -1
            nodes = [mpmath.mpf(sp.N(p, 20)) for p in _breakpoints(f, x, *_ordered(lower, upper))]
        else:
            sign, nodes = 1, [mpmath.mpf(sp.N(p, 20)) if p.is_finite else (mpmath.inf if p == sp.oo else -mpmath.inf)
                              for p in (lower, upper)]
        value, error = mpmath.quad(g, nodes, error=True)
        value = mpmath.re(value) * sign
        return float(value) if error < 1e-8 and mpmath.isfinite(value) else None
    except (ValueError, ZeroDivisionError, TypeError, ArithmeticError, NotImplementedError):
        return None


def exact_integral(f, x, lower, upper):
    sign, pieces = 1, [lower, upper]
    if f.has(sp.Abs, sp.floor):
        if not (lower.is_finite and upper.is_finite):
            return None
        sign = 1 if float(lower) <= float(upper) else -1
        pieces = _breakpoints(f, x, *_ordered(lower, upper))
    total = sp.Integer(0)
    try:
        for a, b in zip(pieces, pieces[1:]):
            g = f
            if f.has(sp.Abs, sp.floor):
                middle = (a + b) / 2
                g = f.replace(sp.floor, lambda u: sp.floor(sp.N(u.subs(x, middle))))
                g = g.replace(sp.Abs, lambda u: u if float(sp.N(u.subs(x, middle))) >= 0 else -u)
            total += sp.integrate(g, (x, a, b))
    except (NotImplementedError, ValueError, TypeError, sp.PolynomialError):
        return None
    return None if total.has(sp.Integral, sp.nan, sp.zoo) else sign * total


def with_values(expr: sp.Expr) -> sp.Expr | None:
    """Replace each definite integral by its value. None when one cannot be trusted."""
    for integral in expr.atoms(sp.Integral):
        if len(integral.limits) != 1 or len(integral.limits[0]) != 3:
            return None
        x, lower, upper = integral.limits[0]
        if integral.free_symbols:
            return None
        value = quadrature(integral.function, x, lower, upper)
        if value is None:
            return None
        expr = expr.subs(integral, sp.Float(value, 17))
    return expr
