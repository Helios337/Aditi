"""The mistakes Aditi can recognise, and the rules that reproduce them.

Each rule makes one known mistake on purpose. If making that mistake on the
student's previous line gives exactly their next line, that is very likely what
they did. This is the "buggy rules" idea from Brown and Burton's work on
diagnosing arithmetic errors, applied to algebra and calculus.
"""

from dataclasses import dataclass

import sympy as sp

from app.mathcore.parser import symbol, to_sympy


@dataclass(frozen=True)
class Misconception:
    id: str
    name: str
    topic: str
    idea: str  # what the student probably believes
    hint: str  # a question that does not give the answer away


_CATALOGUE = [
    ("power_over_sum", "Power spread over a sum", "Algebra", "(a + b)² was treated as a² + b².",
     "Try a = 1 and b = 1. Is (1 + 1)² the same as 1² + 1²? What is missing?"),
    ("function_over_sum", "Function spread over a sum", "Functions", "f(a + b) was treated as f(a) + f(b).",
     "Pick two easy numbers. Does the function of their sum equal the sum of the functions?"),
    ("power_over_product", "Power missed a factor", "Algebra", "The power was applied to only part of a product.",
     "Write (2x)² as (2x)(2x). How many 2s are there?"),
    ("partial_distribution", "Bracket only partly multiplied", "Algebra",
     "The number outside multiplied only the first term in the bracket.",
     "The number outside means that many copies of the whole bracket. Which term was left out?"),
    ("sign_distribution", "Minus sign not carried through a bracket", "Algebra",
     "The minus sign changed the first term but not the rest.",
     "What does the minus in front of the bracket do to every term inside it?"),
    ("bad_cancel", "Cancelled a term, not a factor", "Algebra",
     "A term was cancelled although it is added, not multiplied.",
     "Put x = 1 in the fraction before and after cancelling. Do they agree?"),
    ("exponent_rule", "Exponent laws mixed up", "Algebra", "Exponents were multiplied instead of added, or the reverse.",
     "Write out x² · x³ in full. How many x's are multiplied together?"),
    ("negative_exponent", "Negative exponent read as a minus sign", "Algebra", "a⁻ⁿ was treated as −aⁿ.",
     "Follow the pattern 2², 2¹, 2⁰. What comes next, and is it negative?"),
    ("fraction_add", "Fractions added top and bottom", "Algebra", "a/b + c/d was treated as (a + c)/(b + d).",
     "Is 1/2 + 1/2 equal to 2/4?"),
    ("sqrt_square", "√(x²) taken as x", "Algebra", "√(x²) was replaced by x, which fails for negative x.",
     "Put x = −3 into √(x²). What do you get?"),
    ("abs_ignored", "Modulus dropped", "Functions", "|x − a| was replaced by x − a everywhere.",
     "Where is the inside of the modulus negative? What happens to it there?"),
    ("log_rules", "Log laws mixed up", "Logarithms", "The laws for log of a product and log of a sum were mixed up.",
     "Which one equals log a + log b: log(a + b) or log(ab)? Test it with a = b = 1."),
    ("trig_identity", "Trig identity with the wrong sign", "Trigonometry", "A trig identity was used with a wrong sign.",
     "Test your identity at x = 0 and at x = π/2."),
    ("sign_transpose", "Sign not changed when moving a term", "Equations",
     "A term crossed the equals sign without changing its sign.",
     "What did you do to both sides to move that term? Do the same thing to each side."),
    ("inverse_operation", "Undid multiplication the wrong way", "Equations",
     "A multiplying number was removed with the wrong operation.",
     "The number is multiplying x. Which operation undoes multiplying?"),
    ("lost_root_division", "Divided by something that can be zero", "Equations",
     "Both sides were divided by an expression containing the unknown, which lost a root.",
     "You divided both sides by something. Could that something be zero?"),
    ("dropped_negative_root", "Forgot the negative square root", "Equations", "Only the positive square root was kept.",
     "Which numbers have this square? Is there only one?"),
    ("factor_sign", "Roots read with the wrong sign", "Quadratics", "Signs were swapped while factorising or reading off roots.",
     "Put your root back into the original equation. Does it give zero?"),
    ("extraneous_root", "Did not check for false roots", "Equations",
     "Squaring or clearing a denominator can add roots that do not fit the original equation.",
     "Put each root back into the very first line. Do they all work?"),
    ("inequality_flip", "Inequality sign not flipped", "Inequalities",
     "Both sides were multiplied or divided by a negative number and the sign was not reversed.",
     "2 < 3 is true. Multiply both sides by −1. Is it still true with the same sign?"),
    ("inequality_unknown_sign", "Multiplied an inequality by an unknown sign", "Inequalities",
     "Both sides were multiplied by an expression that may be negative.",
     "You multiplied by something containing x. Is it always positive?"),
    ("inequality_square", "Square root of an inequality", "Inequalities", "x² < a² was treated as x < a only.",
     "Try a large negative number. Does it satisfy your previous line? And this one?"),
    ("product_rule", "Product rule not used", "Differentiation", "(uv)′ was treated as u′v′.",
     "Try u = x and v = x. Is the derivative of x² equal to 1 · 1?"),
    ("quotient_rule", "Quotient rule mistake", "Differentiation", "(u/v)′ was treated as u′/v′, or its terms were swapped.",
     "Write down the quotient rule. Which product comes first on top, and what is underneath?"),
    ("chain_rule", "Inner derivative missing", "Differentiation", "The outside was differentiated but not the inside.",
     "What is inside the function? What is the derivative of that inside part?"),
    ("power_rule", "Power rule mistake", "Differentiation", "The power rule was applied only in part.",
     "In xⁿ, two things happen to n. Did you do both?"),
    ("trig_derivative_sign", "Sign of a trig derivative", "Differentiation", "The sign of the sin or cos derivative is wrong.",
     "Sketch the curve near x = 0. Is it going up or down after that?"),
    ("exp_power_rule", "Power rule used on eˣ", "Differentiation", "eˣ was differentiated as if x were the base.",
     "Is the variable in the base or in the exponent? Which rule fits that?"),
    ("integral_as_derivative", "Differentiated instead of integrating", "Integration", "The integrand was differentiated.",
     "Differentiate your answer. Do you get the integrand back?"),
    ("power_integral", "Did not divide by the new power", "Integration", "xⁿ became xⁿ⁺¹ without dividing by n + 1.",
     "Differentiate your answer. What extra number appears?"),
    ("trig_integral_sign", "Sign of a trig integral", "Integration", "The sign of the sin or cos integral is wrong.",
     "Differentiate your answer. Does the sign match the integrand?"),
    ("inner_constant", "Inner constant not divided out", "Integration", "For f(ax + b), the division by a was missed.",
     "Differentiate your answer with the chain rule. What number is left over?"),
    ("integral_of_product", "Integrated a product factor by factor", "Integration", "∫uv was treated as ∫u · ∫v.",
     "Differentiate your answer with the product rule. Do you get the integrand back?"),
    ("limits_unchanged", "Limits not changed after substitution", "Integration",
     "The variable changed but the old limits were kept.",
     "Your limits are values of x. What is the new variable when x takes those values?"),
    ("limits_order", "Limits subtracted in the wrong order", "Integration", "F(a) − F(b) was used instead of F(b) − F(a).",
     "Which limit do you substitute first, the upper or the lower?"),
    ("sign_slip", "Sign slip", "Accuracy", "One sign changed between these two lines.",
     "Compare the signs of each term in the two lines, one term at a time."),
    ("arithmetic_slip", "Arithmetic slip", "Accuracy", "One number changed; the method looks fine.",
     "The method looks right. Recalculate the numbers in this line."),
]
CATALOGUE = {row[0]: Misconception(*row) for row in _CATALOGUE}


# --- rewriting expressions --------------------------------------------------------


def _terms(node) -> list:
    return node[1] if node[0] == "add" else [node]


def _factors(node) -> list:
    return node[1] if node[0] == "mul" else [node]


def _add(nodes: list):
    return nodes[0] if len(nodes) == 1 else ("add", nodes) if nodes else ("num", "0")


def _mul(nodes: list):
    return nodes[0] if len(nodes) == 1 else ("mul", nodes) if nodes else ("num", "1")


def _negate(node):
    return node[1] if node[0] == "neg" else ("neg", node)


def _is(node, name: str) -> bool:
    return node[0] == "fn" and node[1] == name


def _local_rules(node):
    """Yield (misconception id, wrong replacement) for mistakes at this node."""
    kind = node[0]
    if kind == "pow":
        base, exponent = node[1], node[2]
        if base[0] == "add":
            yield "power_over_sum", _add([
                ("neg", ("pow", t[1], exponent)) if t[0] == "neg" else ("pow", t, exponent) for t in base[1]])
        if base[0] == "mul":
            for i in range(len(base[1])):
                yield "power_over_product", _mul([
                    ("pow", f, exponent) if j == i else f for j, f in enumerate(base[1])])
        if base[0] == "pow":
            yield "exponent_rule", ("pow", base[1], _add([base[2], exponent]))
        if exponent[0] == "neg":
            yield "negative_exponent", ("neg", ("pow", base, exponent[1]))
        if exponent == ("num", "2") and base[0] == "fn" and base[1] in {"sin", "cos"}:
            other = "cos" if base[1] == "sin" else "sin"
            yield "trig_identity", _add([("num", "1"), ("pow", ("fn", other, base[2]), exponent)])
    elif kind == "fn":
        name, argument = node[1], node[2]
        if argument[0] == "add":
            wrong = "power_over_sum" if name == "sqrt" else "function_over_sum"
            if name == "abs":
                yield "abs_ignored", argument
            else:
                yield wrong, _add([("neg", ("fn", name, t[1])) if t[0] == "neg" else ("fn", name, t)
                                   for t in argument[1]])
        elif name == "abs":
            yield "abs_ignored", argument
        if name == "sqrt" and argument[0] == "pow" and argument[2] == ("num", "2"):
            yield "sqrt_square", argument[1]
        if argument[0] == "mul" and argument[1][0][0] == "num" and name in {"sin", "cos", "tan"}:
            yield "function_over_sum", _mul([argument[1][0], ("fn", name, _mul(argument[1][1:]))])
            if name == "cos" and argument[1][0] == ("num", "2"):
                inner = _mul(argument[1][1:])
                yield "trig_identity", _add([("num", "1"), ("mul", [("num", "2"), ("pow", ("fn", "sin", inner), ("num", "2"))])])
                yield "trig_identity", _add([("pow", ("fn", "sin", inner), ("num", "2")),
                                             ("neg", ("pow", ("fn", "cos", inner), ("num", "2")))])
    elif kind == "neg":
        inner = node[1]
        if inner[0] == "add":
            yield "sign_distribution", _add([_negate(inner[1][0]), *inner[1][1:]])
        if inner[0] == "mul":
            yield from _bracket_rules(inner[1], negative=True)
        if inner[0] in {"mul", "pow"}:  # -(x-1)^2 expanded as -x^2 - 2x + 1
            free = sorted(to_sympy(inner).free_symbols, key=str)
            expanded = sp.expand(to_sympy(inner))
            if free and expanded.is_Add and expanded.is_polynomial(*free):
                first = sp.LT(expanded, *free)
                yield "sign_distribution", ("raw", expanded - 2 * first)
    elif kind == "mul":
        yield from _bracket_rules(node[1], negative=False)
        powers = [(f[1], f[2]) if f[0] == "pow" else (f, ("num", "1")) for f in node[1]]
        for i in range(len(powers) - 1):
            if powers[i][0] == powers[i + 1][0]:
                merged = ("pow", powers[i][0], ("mul", [powers[i][1], powers[i + 1][1]]))
                yield "exponent_rule", _mul([*node[1][:i], merged, *node[1][i + 2:]])
    elif kind == "div":
        top, bottom = node[1], node[2]
        if top[0] == "add":
            for i, term in enumerate(top[1]):
                rest = [t for j, t in enumerate(top[1]) if j != i]
                yield "bad_cancel", _add([*rest[:i], ("div", term, bottom), *rest[i:]])
                yield "bad_cancel", _add(rest)
    elif kind == "add":
        terms = node[1]
        for i in range(len(terms)):
            for j in range(i + 1, len(terms)):
                a, b = terms[i], terms[j]
                rest = [t for k, t in enumerate(terms) if k not in (i, j)]
                minus = b[0] == "neg"
                other = b[1] if minus else b
                if a[0] == "div" and other[0] == "div":
                    top = _add([a[1], ("neg", other[1]) if minus else other[1]])
                    yield "fraction_add", _add([("div", top, _add([a[2], other[2]])), *rest])
                for name in ("ln", "log"):
                    if _is(a, name) and _is(other, name):
                        inside = ("neg", other[2]) if minus else other[2]
                        yield "log_rules", _add([("fn", name, _add([a[2], inside])), *rest])
                        if minus:
                            yield "log_rules", _add([("div", a, other), *rest])
    elif kind == "diffat":
        yield "limits_order", ("neg", node)
    elif kind == "deriv":
        f, x = to_sympy(node[1]), symbol(node[2])
        for bug, mistake in _DERIVATIVE_BUGS:
            yield mistake, ("raw", _wrong_derivative(f, x, bug))
    elif kind == "int":
        yield from _integral_rules(node)


def _bracket_rules(factors: list, negative: bool):
    sign = _negate if negative else (lambda n: n)
    for i, factor in enumerate(factors):
        if factor[0] != "add" or len(factors) < 2:
            continue
        outside = [f for j, f in enumerate(factors) if j != i]
        first, *rest = factor[1]
        yield "partial_distribution", _add([sign(_mul([*outside, first])), *rest])
        if negative or outside[0][0] == "neg":
            yield "sign_distribution", _add([
                sign(_mul([*outside, first])), *[_negate(sign(_mul([*outside, t]))) for t in rest]])


def rewrites(node):
    """Every version of the expression with one known mistake in one place."""
    yield from _local_rules(node)
    kind = node[0]
    if kind in {"add", "mul"}:
        for i, child in enumerate(node[1]):
            for mistake, new in rewrites(child):
                yield mistake, (kind, [*node[1][:i], new, *node[1][i + 1:]])
    elif kind == "neg":
        for mistake, new in rewrites(node[1]):
            yield mistake, ("neg", new)
    elif kind in {"div", "pow"}:
        for mistake, new in rewrites(node[1]):
            yield mistake, (kind, new, node[2])
        for mistake, new in rewrites(node[2]):
            yield mistake, (kind, node[1], new)
    elif kind == "fn":
        for mistake, new in rewrites(node[2]):
            yield mistake, ("fn", node[1], new)
    elif kind in {"int", "diffat"}:
        for mistake, new in rewrites(node[1]):
            yield mistake, (kind, new, *node[2:])


# --- calculus ---------------------------------------------------------------------

_DERIVATIVE_BUGS = [
    ("product", "product_rule"), ("ratio", "quotient_rule"), ("swapped", "quotient_rule"),
    ("chain", "chain_rule"), ("keep_power", "power_rule"), ("drop_factor", "power_rule"),
    ("trig_sign", "trig_derivative_sign"), ("exp_power", "exp_power_rule"),
]


def _wrong_derivative(f: sp.Expr, x: sp.Symbol, bug: str) -> sp.Expr:
    """Differentiate correctly except for one kind of mistake."""
    def d(g):
        return _wrong_derivative(g, x, bug)

    if not f.has(x):
        return sp.Integer(0)
    if f == x:
        return sp.Integer(1)
    if f.is_Add:
        return sp.Add(*[d(a) for a in f.args])
    if f.is_Mul:
        constant, rest = f.as_independent(x)
        if constant != 1:
            return constant * d(rest)
        top, bottom = f.as_numer_denom()
        if bottom.has(x) and bug in {"ratio", "swapped"}:
            if bug == "ratio":
                return d(top) / d(bottom)
            return (top * d(bottom) - bottom * d(top)) / bottom**2
        if bug == "product":
            return sp.Mul(*[d(a) for a in f.args])
        return sp.Add(*[sp.Mul(*[d(a) if i == j else a for j, a in enumerate(f.args)]) for i in range(len(f.args))])
    inner_factor = (lambda u: sp.Integer(1) if bug == "chain" else d(u))
    if isinstance(f, sp.exp):
        u = f.args[0]
        return u * sp.exp(u - 1) if bug == "exp_power" else f * inner_factor(u)
    if f.is_Pow and not f.exp.has(x):
        n = f.exp
        if bug == "keep_power":
            return n * f * d(f.base)
        if bug == "drop_factor":
            return f.base ** (n - 1) * d(f.base)
        return n * f.base ** (n - 1) * inner_factor(f.base)
    if f.is_Function and len(f.args) == 1:
        u, t = f.args[0], sp.Dummy(real=True)
        outer = f.func(t).diff(t).subs(t, u)
        if bug == "trig_sign" and isinstance(f, (sp.sin, sp.cos)):
            outer = -outer
        return outer * inner_factor(u)
    return sp.diff(f, x)


def _integral_rules(node):
    _, body, var, lower, upper = node
    f, x = to_sympy(body), symbol(var)

    def finish(antiderivative: sp.Expr):
        if lower is None:
            return ("raw", antiderivative)
        a, b = to_sympy(lower), to_sympy(upper)
        return ("raw", antiderivative.subs(x, b) - antiderivative.subs(x, a))

    yield "integral_as_derivative", finish(sp.diff(f, x))
    terms = sp.Add.make_args(sp.expand(f))
    no_division, factor_by_factor, has_power, has_product = [], [], False, False
    for term in terms:
        constant, rest = term.as_independent(x)
        power = sp.degree(rest, x) if rest.is_polynomial(x) else 0
        has_power |= power >= 1
        no_division.append(constant * rest * x if rest.is_polynomial(x) else sp.integrate(term, x))
        pieces = sp.Mul.make_args(rest)
        has_product |= len(pieces) > 1
        factor_by_factor.append(constant * sp.Mul(*[sp.integrate(p, x) for p in pieces]))
    if has_power:
        yield "power_integral", finish(sp.Add(*no_division))
    if has_product:
        yield "integral_of_product", finish(sp.Add(*factor_by_factor))
    inner = {a.diff(x) for a in f.atoms(sp.Function) | f.atoms(sp.Pow)
             for a in [a.args[0]] if a.has(x) and a.diff(x).is_number and a.diff(x) not in (0, 1)}
    inner |= {a.args[0].diff(x) for a in f.atoms(sp.exp) if a.args[0].diff(x).is_number and a.args[0].diff(x) != 1}
    if not inner and not f.has(sp.sin, sp.cos):
        return
    exact = sp.integrate(f, x)
    if exact.has(sp.Integral):
        return
    if f.has(sp.sin, sp.cos):
        yield "trig_integral_sign", finish(-exact)
    for constant in inner:
        yield "inner_constant", finish(exact * constant)
        yield "inner_constant", finish(exact * constant**2)


# --- rewriting equations ----------------------------------------------------------


def relation_rewrites(left, op: str, right):
    """Yield (misconception id, left, op, right) for one mistake on a relation."""
    for a, b, flipped in ((left, right, False), (right, left, True)):
        def out(new_a, new_b, flipped=flipped):
            return (new_b, op, new_a) if flipped else (new_a, op, new_b)

        for mistake, new in rewrites(a):
            yield mistake, *out(new, b)
        terms = _terms(a)
        for i, term in enumerate(terms):
            rest = [t for j, t in enumerate(terms) if j != i]
            if to_sympy(term) != 0 and (rest or to_sympy(b) != 0):
                yield "sign_transpose", *out(_add(rest), _add([*_terms(b), term]))
        factors = _factors(a[1] if a[0] == "neg" else a)
        if len(factors) > 1 and factors[0][0] == "num":
            others, number = _mul(factors[1:]), factors[0]
            yield "inverse_operation", *out(others, _add([b, ("neg", number)]))
            yield "inverse_operation", *out(others, ("mul", [b, number]))
        if a[0] == "pow" and a[2] in {("num", "2"), ("num", "4")}:
            root = ("pow", b, ("div", ("num", "1"), a[2]))
            yield ("dropped_negative_root" if op == "=" else "inequality_square"), *out(a[1], root)
        if op != "=" and any(to_sympy(n).free_symbols for n in _denominators(a)):
            for bottom in _denominators(a):
                product = ("raw", sp.cancel(to_sympy(a) * to_sympy(bottom)))
                yield "inequality_unknown_sign", *out(product, ("mul", [b, bottom]))


def _denominators(node) -> list:
    if node[0] == "div":
        return [node[2]]
    if node[0] in {"add", "mul"}:
        return [d for child in node[1] for d in _denominators(child)]
    return _denominators(node[1]) if node[0] == "neg" else []
