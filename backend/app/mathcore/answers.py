"""Do two written answers say the same thing? Used to compare independent attempts."""

import re


from app.mathcore import chemistry as chem
from app.mathcore import compare as cmp
from app.mathcore.parser import MathParseError, parse_sympy
from app.mathcore.units import parse_unit, split_number

_LETTER = re.compile(r"^\s*(?:option\s+)?(?:\(\s*([A-Da-d])\s*\)|([A-D])\s*(?:[).:]|$))\s*[:.]?\s*", re.IGNORECASE)
_CURRENCY = re.compile(r"^\s*(?:rs\.?|₹|inr|\$)\s*", re.IGNORECASE)


def split_letter(text: str) -> tuple[str | None, str]:
    match = _LETTER.match(text)
    if not match:
        return None, text.strip()
    return (match[1] or match[2]).upper(), text[match.end():].strip()


def _parts(text: str) -> list[str]:
    text = re.sub(r"(?<=\d),(?=(?:\d{2},)*\d{3}\b)", "", text)  # 1,50,000 and 12,000
    return [p.strip() for p in re.split(r",|;|\bor\b|\band\b", text) if p.strip()]


def _read(text: str):
    """(value, dims or None, exact) or None. ``dims`` is None for '12 apples'."""
    text = _CURRENCY.sub("", text.split("=")[-1].strip().rstrip("."))
    number = split_number(text)
    if number is not None:
        value, rest = number
        if not rest or re.match(r"[%°A-Za-zµμΩ]", rest):
            inexact = bool(re.search(r"\d\.\d|10\s*\^", text))
            if not rest:
                return value, None, not inexact
            if re.fullmatch(r"[a-z]", rest) and not re.search(r"\d\s", text):
                pass  # 5x is algebra, not five of something
            else:
                try:
                    size, dims = parse_unit(rest)
                    return (value, size), dims, False
                except MathParseError:
                    if re.fullmatch(r"[A-Za-z][A-Za-z .'-]*", rest):
                        return value, None, not inexact
    try:
        expr = parse_sympy(text)
    except (MathParseError, ValueError, TypeError):
        return None
    if expr.is_number:
        real = cmp.real(expr)
        return (expr, None, bool(expr.is_rational)) if real is not None else None
    return expr, None, True


def _near(a: float, b: float, tolerance: float) -> bool:
    return a == b or abs(a - b) <= tolerance * max(abs(a), abs(b))


def _same_part(a, b, tolerance: float) -> bool:
    (x, x_dims, x_exact), (y, y_dims, y_exact) = a, b
    if x_dims is not None and y_dims is not None:
        return x_dims == y_dims and _near(float(x[0] * x[1]), float(y[0] * y[1]), tolerance)
    x = x[0] if isinstance(x, tuple) else x
    y = y[0] if isinstance(y, tuple) else y
    if x.is_number and y.is_number:
        limit = 1e-9 if x_exact and y_exact else tolerance
        return _near(float(x), float(y), limit)
    return cmp.compare_expressions(x, y)[0]


def mentions(sentence: str, result: str) -> bool:
    """Does a sentence state every part of a calculated result? 'It reaches 10 m/s' states '10 m/s'."""
    found = []
    for match in re.finditer(r"(?<![\w.^])-?\d", sentence):
        number = split_number(sentence[match.start():match.start() + 80])
        if number is None:
            continue
        value, rest = number
        words = rest.split()
        found.append((value, None, False))
        for size in range(min(len(words), 4), 0, -1):  # the longest unit that can be read
            try:
                unit, dims = parse_unit(" ".join(words[:size]).rstrip(".,;:!?"))
                found[-1] = ((value, unit), dims, False)
                break
            except MathParseError:
                continue
    parts = _parts(split_letter(result)[1])
    if parts and all(re.search(rf"(?<![\w./^-]){re.escape(p)}(?!\w|[/^]|\.\d)", sentence) for p in parts):
        return True  # written in the same way, such as 1/6
    wanted = [_read(p) for p in parts]
    if not wanted or None in wanted:
        return False
    try:
        return all(any(_same_part(w, f, 0.02) for f in found) for w in wanted)
    except (cmp.CannotCheck, TypeError, AttributeError, ValueError, OverflowError):
        return False


def _equation(text: str):
    try:
        left, right = chem.read_equation(text)
        for _, name in left + right:
            chem.parse_formula(name)
        return sorted(left), sorted(right)
    except MathParseError:
        return None


def _is_prose(text: str) -> bool:
    return len(re.findall(r"[A-Za-z]{2,}", text)) >= 3


def same_answer(a: str, b: str, tolerance: float = 0.02) -> bool | None:
    """True, False, or None when the two texts cannot be compared, such as two sentences."""
    (a_letter, a), (b_letter, b) = split_letter(a), split_letter(b)
    if a_letter and b_letter:
        return a_letter == b_letter
    if not a or not b:
        return None
    if re.sub(r"\W+", "", a).casefold() == re.sub(r"\W+", "", b).casefold() and re.search(r"[A-Za-z]{3}", a):
        return True
    if (one := _equation(a)) and (two := _equation(b)):
        return one == two
    ours, theirs = [_read(p) for p in _parts(a)], [_read(p) for p in _parts(b)]
    if not ours or not theirs or None in ours or None in theirs:
        return None
    # A sentence holds other numbers too, so it only disagrees when the result is nowhere in it.
    different = None if (_is_prose(b) and mentions(b, a)) or (_is_prose(a) and mentions(a, b)) else False
    if len(ours) != len(theirs):
        return different
    try:
        left = list(theirs)
        for item in ours:
            match = next((t for t in left if _same_part(item, t, tolerance)), None)
            if match is None:
                return different
            left.remove(match)
        return True
    except (cmp.CannotCheck, TypeError, AttributeError, ValueError, OverflowError):
        return None
