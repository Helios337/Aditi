"""Turn one line of written working into something that can be compared.

A line is a list of branches joined by "or". Each branch is a list of relations
joined by "and". A line with no relation sign is a plain expression.
"""

import re
from dataclasses import dataclass, field

from app.mathcore.parser import MathParseError, normalize, parse

_LEAD = re.compile(
    r"^\s*(?:(?:=>|⇒|∴|→|⟹|⇔|\\implies|\\Rightarrow|\\therefore)|"
    r"(?:so|then|hence|therefore|thus|or|step\s*\d+|\(?\d+[.)])(?=[\s:,])[:,]?)\s*",
    re.IGNORECASE,
)
_RELATION = re.compile(r"(<=|>=|<|>|=)")
_DERIVATIVE_NAME = re.compile(r"^\s*(?:d[a-z]\s*/\s*d[a-z]|[a-zA-Z]\s*'\s*(?:\(\s*[a-z]\s*\))?)\s*$")
_FUNCTION_NAME = re.compile(r"^\s*(?:y|I|[fgFG]\s*\(\s*[a-z]\s*\))\s*$")
FLIP = {"<": ">", ">": "<", "<=": ">=", ">=": "<=", "=": "="}


@dataclass(frozen=True)
class Relation:
    left: tuple
    op: str
    right: tuple


@dataclass
class Line:
    text: str
    branches: list[list[Relation]] = field(default_factory=list)
    chain: list[tuple] = field(default_factory=list)  # for expressions: a = b = c

    @property
    def is_relation(self) -> bool:
        return bool(self.branches)


def clean(text: str) -> str:
    previous = None
    while previous != text:
        previous, text = text, _LEAD.sub("", text)
    return text.strip().rstrip(".;,").strip()


def _pieces(text: str) -> tuple[list[str], list[str]]:
    parts = _RELATION.split(text)
    return parts[0::2], parts[1::2]


def parse_value_line(text: str) -> Line:
    """A line that is a value or function: 'dy/dx = 2x', 'I = a = b', '= 5'."""
    raw = normalize(clean(text))
    sides, ops = _pieces(raw)
    if any(op != "=" for op in ops):
        raise MathParseError("Expected an expression, not an inequality")
    if ops and (not sides[0].strip() or _DERIVATIVE_NAME.match(sides[0]) or _FUNCTION_NAME.match(sides[0])):
        sides = sides[1:]
    if not sides or not all(side.strip() for side in sides):
        raise MathParseError("This line looks incomplete")
    return Line(text, chain=[parse(side) for side in sides])


def _relations(text: str) -> list[Relation]:
    sides, ops = _pieces(text)
    if not ops:
        raise MathParseError("Expected an equation")
    if not all(side.strip() for side in sides):
        raise MathParseError("This line looks incomplete")
    nodes = [parse(side) for side in sides]
    return [Relation(nodes[i], op, nodes[i + 1]) for i, op in enumerate(ops)]


def parse_relation_line(text: str) -> Line:
    """'x = 2 or x = 3', 'x = 2, 3', 'x = ±5', '1 < x < 4', 'x + y = 5, x - y = 1'."""
    raw = normalize(clean(text))
    raw = re.sub(r"\bor\b", "∨", raw, flags=re.IGNORECASE)
    raw = re.sub(r"\band\b|&", "∧", raw, flags=re.IGNORECASE)
    branches: list[list[Relation]] = []
    for option in raw.split("∨"):
        group: list[list[Relation]] = [[]]
        previous: str | None = None
        for part in re.split(r"∧|,(?![^(\[]*[)\]])", option):
            if not part.strip():
                continue
            if not _RELATION.search(part):  # 'x = 2, 3': another value for the same unknown
                if previous is None:
                    raise MathParseError("Expected an equation")
                part = f"{previous}={part}"
            unknown = _RELATION.split(part)[0].strip()
            variants = [part.replace("±", "+"), part.replace("±", "-")] if "±" in part else [part]
            parsed = [_relations(v) for v in variants]
            if unknown == previous and re.fullmatch(r"[a-zA-Z]", unknown) and "∧" not in option:
                branches.extend(parsed)  # 'x = 2, x = 3' lists two roots
            else:
                group = [g + p for g in group for p in parsed]
            previous = unknown
        branches.extend(g for g in group if g)
    if not branches:
        raise MathParseError("Expected an equation")
    return Line(text, branches=branches)


def has_relation(text: str) -> bool:
    raw = normalize(clean(text))
    sides, ops = _pieces(raw)
    return bool(ops) and bool(sides[0].strip()) and not _FUNCTION_NAME.match(sides[0]) \
        and not _DERIVATIVE_NAME.match(sides[0])
