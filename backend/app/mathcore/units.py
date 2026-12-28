"""Quantities with units, for physics and chemistry.

A formula is worked out in SI units and then tested for dimensions: if every
metre, kilogram and second is made a different size, a correct formula scales
exactly as its unit says. A wrong one, such as v = u + a/t, does not.
"""

import re
from dataclasses import dataclass
from functools import lru_cache

import sympy as sp

from app.mathcore.parser import MathParseError, parse_sympy

BASES = ("m", "kg", "s", "A", "K", "mol")
_ZERO = (0,) * len(BASES)


class UnitError(MathParseError):
    """The unit is unknown, or the units of a formula do not fit."""


def _dims(**powers: int) -> tuple[int, ...]:
    return tuple(powers.get(base, 0) for base in BASES)


# name: (size in SI units, dimensions)
_PREFIXABLE = {
    "m": ("1", _dims(m=1)), "g": ("1/1000", _dims(kg=1)), "s": ("1", _dims(s=1)), "A": ("1", _dims(A=1)),
    "K": ("1", _dims(K=1)), "mol": ("1", _dims(mol=1)), "Hz": ("1", _dims(s=-1)),
    "N": ("1", _dims(kg=1, m=1, s=-2)), "J": ("1", _dims(kg=1, m=2, s=-2)), "W": ("1", _dims(kg=1, m=2, s=-3)),
    "Pa": ("1", _dims(kg=1, m=-1, s=-2)), "C": ("1", _dims(A=1, s=1)), "V": ("1", _dims(kg=1, m=2, s=-3, A=-1)),
    "ohm": ("1", _dims(kg=1, m=2, s=-3, A=-2)), "F": ("1", _dims(kg=-1, m=-2, s=4, A=2)),
    "H": ("1", _dims(kg=1, m=2, s=-2, A=-2)), "T": ("1", _dims(kg=1, s=-2, A=-1)),
    "Wb": ("1", _dims(kg=1, m=2, s=-2, A=-1)), "eV": ("1.602176634e-19", _dims(kg=1, m=2, s=-2)),
    "L": ("1/1000", _dims(m=3)), "cal": ("4.184", _dims(kg=1, m=2, s=-2)), "bar": ("100000", _dims(kg=1, m=-1, s=-2)),
    "M": ("1000", _dims(mol=1, m=-3)),
}
_OTHER = {
    "min": ("60", _dims(s=1)), "h": ("3600", _dims(s=1)), "hr": ("3600", _dims(s=1)), "day": ("86400", _dims(s=1)),
    "year": ("31557600", _dims(s=1)), "atm": ("101325", _dims(kg=1, m=-1, s=-2)),
    "kmph": ("5/18", _dims(m=1, s=-1)), "u": ("1.66053906660e-27", _dims(kg=1)),
    "tonne": ("1000", _dims(kg=1)), "rad": ("1", _ZERO), "%": ("1/100", _ZERO),
}
_ALIASES = {
    "l": "L", "Ω": "ohm", "Ohm": "ohm", "ohms": "ohm", "sec": "s", "second": "s", "seconds": "s", "metre": "m",
    "metres": "m", "meter": "m", "meters": "m", "hour": "h", "hours": "h", "minute": "min", "minutes": "min",
    "days": "day", "years": "year", "litre": "L", "litres": "L", "liter": "L", "liters": "L", "gram": "g",
    "grams": "g", "newton": "N", "newtons": "N", "joule": "J", "joules": "J", "watt": "W", "watts": "W",
    "volt": "V", "volts": "V", "ampere": "A", "amperes": "A", "mole": "mol", "moles": "mol", "amu": "u",
    "deg": "degree", "degrees": "degree", "°": "degree", "radian": "rad", "radians": "rad",
}
_PREFIXES = {"k": 3, "M": 6, "G": 9, "c": -2, "d": -1, "m": -3, "u": -6, "µ": -6, "μ": -6, "n": -9, "p": -12}
_NONE = {"", "none", "no unit", "unitless", "dimensionless", "1"}


@lru_cache(maxsize=512)
def _one_unit(name: str) -> tuple[sp.Expr, tuple[int, ...]]:
    name = _ALIASES.get(name, name)
    if name == "degree":
        return sp.pi / 180, _ZERO
    if name in _OTHER or name in _PREFIXABLE:
        size, dims = _OTHER.get(name) or _PREFIXABLE[name]
        return sp.Rational(size), dims
    rest = _ALIASES.get(name[1:], name[1:])
    if name[:1] in _PREFIXES and rest in _PREFIXABLE:
        size, dims = _PREFIXABLE[rest]
        return sp.Rational(size) * sp.Integer(10) ** _PREFIXES[name[0]], dims
    raise UnitError(f"Unknown unit: {name[:20]}")


_UNIT_TOKEN = re.compile(r"\s*(?:(?P<name>[A-Za-zµμΩ°%]+)\s*(?:\^?\s*\(?(?P<power>-?\d)\)?)?|(?P<op>[*/()·.]))")


@lru_cache(maxsize=512)
def parse_unit(text: str) -> tuple[sp.Expr, tuple[int, ...]]:
    """'m/s^2', 'kg m^2 s^-2', 'J/(mol K)' -> (size in SI, dimensions)."""
    text = text.strip().translate(str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-"))
    if text.lower() in _NONE:
        return sp.Integer(1), _ZERO
    if len(text) > 40:
        raise UnitError("Unit is too long")
    size, dims = sp.Integer(1), _ZERO
    position, sign, stack, seen = 0, 1, [1], False
    while position < len(text):
        match = _UNIT_TOKEN.match(text, position)
        if not match:
            raise UnitError(f"Unknown unit: {text[:20]}")
        position = match.end()
        if match["name"]:
            one, powers = _one_unit(match["name"])
            power = int(match["power"] or 1) * sign * stack[-1]
            size *= one**power
            dims = tuple(a + b * power for a, b in zip(dims, powers))
            sign, seen = 1, True
        elif match["op"] == "/":
            sign = -1
        elif match["op"] == "(":
            stack.append(stack[-1] * sign)
            sign = 1
        elif match["op"] == ")":
            if len(stack) == 1:
                raise UnitError(f"Unknown unit: {text[:20]}")
            stack.pop()
    if not seen or len(stack) != 1:
        raise UnitError(f"Unknown unit: {text[:20]}")
    return size, dims


@dataclass(frozen=True)
class Quantity:
    si: sp.Expr
    dims: tuple[int, ...]
    unit: str = ""

    @property
    def number(self) -> sp.Expr:
        """The value in its own unit."""
        return self.si / parse_unit(self.unit)[0]

    def __str__(self) -> str:
        unit = "" if self.unit.strip().lower() in _NONE else " " + self.unit.strip()
        return show_number(float(self.number)) + unit


def show_number(value: float) -> str:
    """Four significant figures, the way a school book writes them."""
    if value == 0:
        return "0"
    if abs(value - round(value)) < 1e-9 * abs(value) and abs(value) < 1e6:
        return str(round(value))
    if 1e-3 <= abs(value) < 1e6:
        return f"{float(f'{value:.4g}'):.10f}".rstrip("0").rstrip(".")
    digits, power = f"{value:.3e}".split("e")
    return f"{digits.rstrip('0').rstrip('.')} x 10^{int(power)}"


_NUMBER = re.compile(
    r"^\s*(?P<sign>[-+−]?)\s*(?:(?P<ten>10\s*\^\s*\(?\s*[-−]?\d+\s*\)?)"
    r"|(?P<num>\d+(?:\.\d+)?|\.\d+)(?:/(?P<den>\d+))?(?:[eE](?P<exp>[-+]?\d+)(?![A-Za-z]))?"
    r"(?:\s*(?:x|X|×|\*|·)\s*10\s*\^?\s*\(?\s*(?P<power>[-−]?\d+)\s*\)?)?)"
)


def split_number(text: str) -> tuple[sp.Rational, str] | None:
    """'1.6 x 10^-19 C' -> (number, 'C'). None when the text does not start with a number."""
    text = text.translate(str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-"))
    match = _NUMBER.match(text)
    if not match:
        return None
    if match["ten"]:
        value, power = sp.Integer(1), int(re.sub(r"[^\d-]", "", match["ten"].split("^")[1].replace("−", "-")))
    else:
        if match["den"] and int(match["den"]) == 0:
            return None
        value = sp.Rational(match["num"]) / int(match["den"] or 1)
        power = int(match["exp"] or 0) + int((match["power"] or "0").replace("−", "-"))
    if abs(power) > 60 or len(match.group()) > 40:
        return None
    value *= sp.Integer(10) ** power
    return (-value if match["sign"] in "-−" and match["sign"] else value), text[match.end():].strip()


def parse_quantity(text: str) -> Quantity:
    parts = split_number(str(text))
    if parts is None:
        raise UnitError(f"Cannot read the value '{str(text)[:20]}'")
    size, dims = parse_unit(parts[1])
    return Quantity(parts[0] * size, dims, parts[1])


# Unrelated sizes, so that two different units never scale alike by accident.
_SCALES = [sp.Rational(s) for s in ("1.37", "0.71", "1.93", "0.83", "1.21", "1.59")]


def _scale(dims: tuple[int, ...]) -> sp.Expr:
    return sp.Mul(*[s**d for s, d in zip(_SCALES, dims)])


def _value(expr: sp.Expr, values: dict) -> float:
    result = sp.N(expr.subs(values), 25)
    if not result.is_number or not result.is_finite or abs(sp.im(result)) > 1e-12 * abs(result):
        raise UnitError("The formula has no real value")
    return float(sp.re(result))


def evaluate_formula(text: str, values: dict[str, Quantity], unit: str) -> tuple[Quantity, bool]:
    """Work a formula out in SI units. Raises when its units do not fit."""
    expr = parse_sympy(text)
    known = {}
    for name, quantity in values.items():
        variable = parse_sympy(str(name))
        if not variable.is_Symbol:
            raise UnitError(f"'{name}' cannot name a value. Use one letter, or a form such as v_0")
        known[variable] = quantity
    missing = expr.free_symbols - set(known)
    if missing:
        raise UnitError(f"No value for {', '.join(sorted(map(str, missing)))}")
    size, dims = parse_unit(unit)
    plain = _value(expr, {k: q.si for k, q in known.items()})
    scaled = _value(expr, {k: q.si * _scale(q.dims) for k, q in known.items()})
    expected = plain * float(_scale(dims))
    if abs(scaled - expected) > 1e-9 * max(abs(scaled), abs(expected)):
        raise UnitError(f"The units of '{text[:60]}' do not give {unit or 'a plain number'}")
    return Quantity(sp.Float(plain, 17), dims, unit), plain != 0
