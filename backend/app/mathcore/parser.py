"""Safe parser for the maths students type and vision models transcribe.

SymPy's ``parse_expr`` runs Python ``eval``, so it must never see user input.
This parser turns text into a small syntax tree made of tuples, and
``to_sympy`` builds SymPy objects from that tree. Nothing is evaluated.

The tree also keeps the student's structure, e.g. ``2(x+3)`` stays a product.
SymPy would expand it at once, and the misconception rules need to see it.

Nodes: ("num", str) ("sym", name) ("add", [..]) ("mul", [..]) ("neg", a)
       ("div", a, b) ("pow", a, b) ("fn", name, a) ("deriv", a, var)
       ("int", a, var, lo, hi) ("diffat", a, var, lo, hi)
"""

import re
from functools import lru_cache

import sympy as sp

MAX_LENGTH = 400


class MathParseError(ValueError):
    """The text is not maths this parser understands."""


FUNCTIONS = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "cot": sp.cot, "sec": sp.sec,
    "csc": sp.csc, "cosec": sp.csc, "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "arcsin": sp.asin, "arccos": sp.acos, "arctan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "ln": sp.log, "log": sp.log, "exp": sp.exp, "sqrt": sp.sqrt, "abs": sp.Abs,
    "factorial": sp.factorial, "floor": sp.floor,
}
INVERSES = {"sin": "asin", "cos": "acos", "tan": "atan"}
CONSTANTS = {"pi": sp.pi, "e": sp.E, "i": sp.I, "oo": sp.oo}
GREEK = {"alpha", "beta", "gamma", "delta", "theta", "lambda", "mu", "omega", "phi"}
WORDS = sorted([*FUNCTIONS, "pi", "oo", "inf", "infinity", *GREEK], key=len, reverse=True)

_UNICODE = {
    "−": "-", "–": "-", "—": "-", "×": "*", "·": "*", "⋅": "*", "÷": "/", "π": " pi ",
    "∞": " oo ", "√": " sqrt ", "≤": "<=", "≥": ">=", "θ": " theta ", "α": " alpha ",
    "β": " beta ", "λ": " lambda ", "′": "'", "’": "'", "\u00a0": " ", "⁻": "^-",
}
_SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def _latex_to_text(text: str) -> str:
    text = re.sub(r"\\(left|right|displaystyle|,|;|!|quad)", " ", text)
    text = re.sub(r"\\(?:text|mathrm)\s*\{([^{}]*)\}", r" \1 ", text)
    for name, repl in {"cdot": "*", "times": "*", "div": "/", "leq": "<=", "geq": ">=",
                       "le": "<=", "ge": ">=", "infty": " oo ", "pm": "±", "int": "∫"}.items():
        text = re.sub(rf"\\{name}(?![a-zA-Z])", repl, text)
    # \frac{a}{b}: innermost first, so nested fractions work.
    frac = re.compile(r"\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}")
    root = re.compile(r"\\?sqrt\s*\[([^\[\]]*)\]\s*\{([^{}]*)\}")
    group = re.compile(r"(\\sqrt|\^|_)\s*\{([^{}]*)\}")
    for _ in range(40):
        new = root.sub(r"((\2)^(1/(\1)))", frac.sub(r"((\1)/(\2))", text))
        new = group.sub(r"\1(\2)", new)
        if new == text:
            break
        text = new
    text = re.sub(r"\\([a-zA-Z]+)", r" \1 ", text)
    if "\\" in text:
        raise MathParseError("Unsupported LaTeX")
    return text.replace("{", "(").replace("}", ")")


def normalize(text: str) -> str:
    if len(text) > MAX_LENGTH:
        raise MathParseError("This line is too long to check")
    text = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+", lambda m: "^" + m.group().translate(_SUPERSCRIPTS), text)
    text = text.replace("^-^", "^-").replace("**", "^").replace("$", "")
    for char, repl in _UNICODE.items():
        text = text.replace(char, repl)
    text = re.sub(r"(?<![A-Za-z])int(?![a-z])", "∫", _latex_to_text(text))
    return text.strip()


_TOKEN = re.compile(
    r"\s*(?:(?P<deriv>d\s*/\s*d[a-z](?![a-z]))|(?P<num>\d+(?:\.\d+)?|\.\d+)"
    r"|(?P<name>[A-Za-z]+)|(?P<op>[-+*/^()|\[\]_!,∫]))"
)


def _split_name(name: str, in_integral: bool) -> list[tuple[str, str]]:
    """Split run-together letters: 'xsin' -> x, sin and 'xdx' -> x, dx."""
    out: list[tuple[str, str]] = []
    while name:
        if in_integral and re.fullmatch(r"d[a-z]", name):
            out.append(("dvar", name[1]))
            break
        word = next((w for w in WORDS if name.lower().startswith(w)), None)
        if word:
            canonical = "oo" if word in {"inf", "infinity"} else word
            out.append(("fn" if word in FUNCTIONS else "sym", canonical))
            name = name[len(word):]
        else:
            out.append(("sym", name[0]))
            name = name[1:]
    # "hence" is a word, not h*e*n*c*e. Refuse it instead of guessing.
    if sum(kind == "sym" and len(value) == 1 for kind, value in out) > 3:
        raise MathParseError("This looks like words, not maths")
    return out


def tokenize(text: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    position, integrals = 0, 0
    text = text.rstrip()
    while position < len(text):
        match = _TOKEN.match(text, position)
        if not match:
            raise MathParseError(f"Cannot read '{text[position:].strip()[:12]}'")
        position = match.end()
        if match["deriv"]:
            tokens.append(("deriv", match["deriv"][-1]))
        elif match["num"]:
            if len(match["num"]) > 15:
                raise MathParseError("Number is too long")
            tokens.append(("num", match["num"]))
        elif match["name"]:
            pieces = _split_name(match["name"], integrals > 0)
            integrals -= sum(kind == "dvar" for kind, _ in pieces)
            tokens.extend(pieces)
        else:
            integrals += match["op"] == "∫"
            tokens.append(("op", match["op"]))
    return tokens


class _Parser:
    def __init__(self, tokens: list[tuple[str, str]]):
        self.tokens = tokens
        self.i = 0
        self.abs_depth = 0
        self.depth = 0

    def peek(self) -> tuple[str, str]:
        return self.tokens[self.i] if self.i < len(self.tokens) else ("end", "")

    def next(self) -> tuple[str, str]:
        token = self.peek()
        self.i += 1
        return token

    def accept(self, op: str) -> bool:
        if self.peek() == ("op", op):
            self.i += 1
            return True
        return False

    def expect(self, op: str) -> None:
        if not self.accept(op):
            raise MathParseError(f"Expected '{op}'")

    def expr(self):
        self.depth += 1
        if self.depth > 40:
            raise MathParseError("Too many nested brackets")
        terms = [self.term()]
        while self.peek() in (("op", "+"), ("op", "-")):
            sign = self.next()[1]
            term = self.term()
            terms.append(term if sign == "+" else ("neg", term))
        self.depth -= 1
        return terms[0] if len(terms) == 1 else ("add", terms)

    def starts_factor(self) -> bool:
        kind, value = self.peek()
        if kind in {"num", "sym", "fn", "deriv"}:
            return True
        return kind == "op" and (value in "([∫" or (value == "|" and not self.abs_depth))

    def term(self):
        node = self.unary()
        while True:
            if self.accept("*"):
                node = _mul(node, self.unary())
            elif self.accept("/"):
                node = ("div", node, self.unary())
            elif self.starts_factor():
                if self.peek()[0] == "num" and self.tokens[self.i - 1][0] == "num":
                    raise MathParseError("Two numbers in a row")
                node = _mul(node, self.power())
            else:
                return node

    def unary(self):
        negative = False
        while self.peek() in (("op", "+"), ("op", "-")):
            negative ^= self.next()[1] == "-"
        node = self.power()
        return ("neg", node) if negative else node

    def power(self):
        node = self.atom()
        while self.accept("!"):
            node = ("fn", "factorial", node)
        if self.accept("^"):
            return ("pow", node, self.unary())
        return node

    def bound(self):
        negative = self.accept("-")
        node = self.atom()
        return ("neg", node) if negative else node

    def limits(self):
        if not self.accept("_"):
            return None, None
        lower = self.bound()
        self.expect("^")
        return lower, self.bound()

    def function(self, name: str):
        exponent = None
        if name == "log" and self.accept("_"):
            base = self.atom()
            return ("div", ("fn", "log", self.argument()), ("fn", "log", base))
        if self.accept("^"):
            exponent = self.unary()
        if exponent == ("neg", ("num", "1")) and name in INVERSES:
            return ("fn", INVERSES[name], self.argument())
        node = ("fn", name, self.argument())
        return ("pow", node, exponent) if exponent is not None else node

    def argument(self):
        if self.peek() == ("op", "("):
            return self.atom()
        if self.peek()[0] == "fn":  # sin sqrt x
            return self.power()
        # sin 2x: take the factors up to the next operator or function
        node = self.power()
        while self.peek()[0] in {"num", "sym"}:
            node = _mul(node, self.power())
        return node

    def atom(self):
        kind, value = self.next()
        if kind == "num":
            return ("num", value)
        if kind == "sym":
            if self.peek() == ("op", "_") and self.i + 1 < len(self.tokens):
                self.i += 1
                return ("sym", f"{value}_{self.next()[1]}")
            return ("sym", value)
        if kind == "fn":
            return self.function(value)
        if kind == "deriv":
            return ("deriv", self.power(), value)
        if kind == "op":
            if value == "(":
                depth, self.abs_depth = self.abs_depth, 0
                node = self.expr()
                self.expect(")")
                self.abs_depth = depth
                return node
            if value == "[":
                node = self.expr()
                self.expect("]")
                lower, upper = self.limits()
                return node if lower is None else ("diffat", node, None, lower, upper)
            if value == "|":
                self.abs_depth += 1
                node = self.expr()
                self.expect("|")
                self.abs_depth -= 1
                return ("fn", "abs", node)
            if value == "∫":
                lower, upper = self.limits()
                node = ("num", "1") if self.peek()[0] == "dvar" else self.expr()
                kind, var = self.next()
                if kind != "dvar":
                    raise MathParseError("An integral needs dx at the end")
                return ("int", node, var, lower, upper)
        raise MathParseError("This line looks incomplete")


def _mul(a, b):
    left = a[1] if a[0] == "mul" else [a]
    return ("mul", [*left, b])


@lru_cache(maxsize=512)
def parse(text: str):
    """Parse one expression (no = or <) into a syntax tree."""
    parser = _Parser(tokenize(normalize(text)))
    node = parser.expr()
    if parser.i != len(parser.tokens):
        raise MathParseError(f"Unexpected '{parser.peek()[1]}'")
    return node


@lru_cache(maxsize=256)
def symbol(name: str) -> sp.Symbol:
    # z is complex by convention; everything else in school maths is real.
    return sp.Symbol(name) if name.startswith("z") else sp.Symbol(name, real=True)


def to_sympy(node) -> sp.Expr:
    kind = node[0]
    if kind == "num":
        return sp.Rational(node[1])
    if kind == "sym":
        return CONSTANTS.get(node[1]) or symbol(node[1])
    if kind == "add":
        return sp.Add(*[to_sympy(a) for a in node[1]])
    if kind == "mul":
        return sp.Mul(*[to_sympy(a) for a in node[1]])
    if kind == "neg":
        return -to_sympy(node[1])
    if kind == "div":
        denominator = to_sympy(node[2])
        if denominator == 0:
            raise MathParseError("Division by zero")
        return to_sympy(node[1]) / denominator
    if kind == "pow":
        base, exponent = to_sympy(node[1]), to_sympy(node[2])
        if exponent.is_number and abs(sp.N(exponent)) > 200:
            raise MathParseError("Exponent is too large")
        if base.is_number and base.is_finite and abs(sp.N(base)) > 10**12:
            raise MathParseError("Number is too large")
        return base**exponent
    if kind == "fn":
        argument = to_sympy(node[2])
        if node[1] == "factorial" and argument.is_number and abs(argument) > 200:
            raise MathParseError("Factorial is too large")
        return FUNCTIONS[node[1]](argument)
    if kind == "deriv":
        return sp.diff(to_sympy(node[1]), symbol(node[2]))
    if kind == "int":
        _, body, var, lower, upper = node
        if lower is None:
            return sp.Integral(to_sympy(body), symbol(var))
        return sp.Integral(to_sympy(body), (symbol(var), to_sympy(lower), to_sympy(upper)))
    if kind == "diffat":
        _, body, _, lower, upper = node
        value = to_sympy(body)
        free = sorted(value.free_symbols, key=str)
        if not free:
            return sp.Integer(0)
        var = symbol("x") if symbol("x") in free else free[0]
        return value.subs(var, to_sympy(upper)) - value.subs(var, to_sympy(lower))
    if kind == "raw":  # built by the misconception rules, never by the parser
        return node[1]
    raise MathParseError("Unknown expression")


def parse_sympy(text: str) -> sp.Expr:
    return to_sympy(parse(text))
