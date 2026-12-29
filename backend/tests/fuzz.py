"""Random correct solutions: none may be marked wrong. python -m tests.fuzz [seed] [seconds]"""

import random
import sys
import time

import sympy as sp

from app.mathcore.checker import check_working

x = sp.Symbol("x", real=True)


def text(e) -> str:
    return sp.sstr(e).replace("**", "^").replace("Abs(", "abs(")


def solution(r: random.Random) -> list[str]:
    a, b, c, k = r.randint(-6, 6), r.randint(-6, 6), r.randint(1, 5), r.choice([2, 3, 5])
    kind = r.randrange(10)
    if kind == 0:  # quadratic
        f = k * (x - a) * (x - b)
        return [f"{text(sp.expand(f))} = 0", f"{text(f)} = 0", f"x = {a}" if a == b else f"x = {a} or x = {b}"]
    if kind == 1:  # irrational roots by the formula
        d = a * a + 4 * c
        return [f"x^2 + ({a})x - {c} = 0", f"x = ({-a} ± sqrt({d}))/2"]
    if kind == 2:  # rearranging
        return [f"{k}x + ({a}) = {b} - {c}x", f"{k + c}x = {b - a}", f"x = {text(sp.Rational(b - a, k + c))}"]
    if kind == 3:  # derivative, unsimplified then simplified
        f = r.choice([x**c * sp.sin(k * x), sp.exp(k * x) * (x - a), sp.log(x**2 + c), (x + a) / (x**2 + c),
                      (k * x + b) ** (c + 1), sp.sqrt(x**2 + c), sp.tan(k * x), x ** x])
        return [f"y = {text(f)}", f"dy/dx = {text(sp.diff(f, x))}", f"dy/dx = {text(sp.simplify(sp.diff(f, x)))}"]
    if kind == 4:  # integral
        f = r.choice([x**c, sp.cos(k * x), x * sp.exp(k * x), 1 / (x**2 + c * c), (k * x + b) ** c, sp.log(x)])
        return [f"∫({text(f)}) dx", f"{text(sp.integrate(f, x))} + C"]
    if kind == 5:  # definite integral with a corner, split at it
        lo, hi = -7, 8
        return [f"∫_{lo}^{hi} |x - ({a})| dx", f"∫_{lo}^({a}) ({a} - x) dx + ∫_({a})^{hi} (x - ({a})) dx",
                text(sp.Rational((a - lo) ** 2 + (hi - a) ** 2, 2))]
    if kind == 6:  # quadratic inequality
        lo, hi = min(a, b), max(a, b) + 1
        f = sp.expand((x - lo) * (x - hi))
        return [f"{text(f)} < 0", f"(x - ({lo}))(x - ({hi})) < 0", f"{lo} < x < {hi}"] if r.random() < 0.5 else \
            [f"{text(f)} >= 0", f"x <= {lo} or x >= {hi}"]
    if kind == 7:  # rational expression
        f = c / (x - a) + k / (x + b + 7)
        return [text(f), text(sp.together(f)), text(sp.apart(sp.together(f)))]
    if kind == 8:  # modulus and radical equations
        if r.random() < 0.5:
            return [f"|x - ({a})| = {c}", f"x - ({a}) = {c} or x - ({a}) = -{c}", f"x = {a + c} or x = {a - c}"]
        return [f"sqrt(x + {c * c - a}) = {c}", f"x + {c * c - a} = {c * c}", f"x = {a}"]
    return [f"(x + ({a}))^3 - (x - ({b}))^2", text(sp.expand((x + a) ** 3 - (x - b) ** 2))]


def main() -> int:
    seed, seconds = int(sys.argv[1]) if len(sys.argv) > 1 else 0, float(sys.argv[2]) if len(sys.argv) > 2 else 30
    r, start, done, bad, unclear = random.Random(seed), time.time(), 0, 0, 0
    while time.time() - start < seconds:
        lines = solution(r)
        try:
            report = check_working(lines)
        except Exception as exc:  # noqa: BLE001 - every failure is a finding here
            print("ERROR", lines, type(exc).__name__, exc)
            bad += 1
            continue
        done += 1
        unclear += report["verdict"] == "unclear"
        if report["verdict"] == "wrong":
            bad += 1
            print("FALSE ALARM", lines, report["first_wrong"], report["witness"])
    print(f"seed {seed}: {done} correct solutions, {bad} problems, {unclear} not fully checked")
    return bad


if __name__ == "__main__":
    sys.exit(bool(main()))
