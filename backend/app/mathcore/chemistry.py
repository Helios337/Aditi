"""Balance chemical equations and add up molar masses. No AI model is involved."""

import re
from collections import Counter

import sympy as sp

from app.mathcore.parser import MathParseError
from app.mathcore.units import Quantity, _dims

MASSES = {
    "H": 1.008, "He": 4.0026, "Li": 6.94, "Be": 9.0122, "B": 10.81, "C": 12.011, "N": 14.007, "O": 15.999,
    "F": 18.998, "Ne": 20.180, "Na": 22.990, "Mg": 24.305, "Al": 26.982, "Si": 28.085, "P": 30.974, "S": 32.06,
    "Cl": 35.45, "Ar": 39.95, "K": 39.098, "Ca": 40.078, "Sc": 44.956, "Ti": 47.867, "V": 50.942, "Cr": 51.996,
    "Mn": 54.938, "Fe": 55.845, "Co": 58.933, "Ni": 58.693, "Cu": 63.546, "Zn": 65.38, "Ga": 69.723, "Ge": 72.630,
    "As": 74.922, "Se": 78.971, "Br": 79.904, "Kr": 83.798, "Rb": 85.468, "Sr": 87.62, "Y": 88.906, "Zr": 91.224,
    "Nb": 92.906, "Mo": 95.95, "Ru": 101.07, "Rh": 102.91, "Pd": 106.42, "Ag": 107.87, "Cd": 112.41, "In": 114.82,
    "Sn": 118.71, "Sb": 121.76, "Te": 127.60, "I": 126.90, "Xe": 131.29, "Cs": 132.91, "Ba": 137.33, "La": 138.91,
    "Ce": 140.12, "W": 183.84, "Os": 190.23, "Ir": 192.22, "Pt": 195.08, "Au": 196.97, "Hg": 200.59, "Tl": 204.38,
    "Pb": 207.2, "Bi": 208.98, "Ra": 226.0, "Th": 232.04, "U": 238.03,
}
ARROW = re.compile(r"\s*(?:<?[-=]+>|→|⟶|⇌|⇒|(?<![<>])=)\s*")
_PLUS = re.compile(r"\s+\+\s*|\+(?=\s*\d*[A-Z(\[])")
_STATE = re.compile(r"\s*\((?:s|l|g|aq)\)")
_PIECE = re.compile(r"([A-Z][a-z]?)(\d*)|([(\[])|([)\]])(\d*)")


class ChemistryError(MathParseError):
    """The text is not a formula or an equation that can be balanced."""


def _group(text: str) -> Counter:
    stack, position = [Counter()], 0
    while position < len(text):
        match = _PIECE.match(text, position)
        if not match:
            raise ChemistryError(f"Cannot read the formula '{text[:20]}'")
        position = match.end()
        element, count, opened, closed, times = match.groups()
        if element:
            if element not in MASSES:
                raise ChemistryError(f"Unknown element: {element}")
            stack[-1][element] += int(count or 1)
        elif opened:
            stack.append(Counter())
        elif closed:
            if len(stack) == 1:
                raise ChemistryError(f"Cannot read the formula '{text[:20]}'")
            inner = stack.pop()
            for name, n in inner.items():
                stack[-1][name] += n * int(times or 1)
    if len(stack) != 1 or not stack[0]:
        raise ChemistryError(f"Cannot read the formula '{text[:20]}'")
    return stack[0]


def parse_formula(text: str) -> tuple[Counter, int]:
    """'Ca(OH)2' or 'SO4^2-' -> (atoms, charge)."""
    text = _STATE.sub("", text.translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789"))).strip()
    if not 0 < len(text) <= 40 or re.search(r"\d{4}", text):
        raise ChemistryError("This is not a chemical formula")
    if re.fullmatch(r"e\^?[-−]?", text):
        return Counter(), -1
    charge = 0
    if match := re.search(r"\^\(?(\d*)([+−-])\)?$", text) or re.search(r"(?<=[A-Za-z)\]])()([+−-])$", text):
        charge = int(match[1] or 1) * (1 if match[2] == "+" else -1)
        text = text[:match.start()]
    elif text[-1] in "+-−":
        raise ChemistryError("Write a charge with ^, such as Fe^3+")
    atoms: Counter = Counter()
    for part in re.split(r"[.·*]", text):  # water in crystals: CuSO4.5H2O
        lead = re.match(r"\d*", part).group()
        for name, n in _group(part[len(lead):]).items():
            atoms[name] += n * int(lead or 1)
    return atoms, charge


def _species(side: str) -> list[tuple[int, str]]:
    out = []
    for item in _PLUS.split(side.strip()):
        match = re.match(r"\s*(\d*)\s*(\S.*)$", item)
        if not match:
            raise ChemistryError("The equation looks incomplete")
        out.append((int(match[1] or 1), re.sub(r"\s+", "", match[2])))
    return out


def read_equation(text: str) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    sides = ARROW.split(text.strip())
    if len(sides) != 2 or not all(s.strip() for s in sides) or len(text) > 200:
        raise ChemistryError("Write the equation as reactants -> products")
    left, right = _species(sides[0]), _species(sides[1])
    if len(left) + len(right) > 10:
        raise ChemistryError("This equation has too many substances")
    return left, right


def balance(text: str) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    left, right = read_equation(text)
    names = [name for _, name in left + right]
    if len(set(names)) != len(names):
        raise ChemistryError("The same substance is on the page twice")
    parsed = [parse_formula(name) for name in names]
    signs = [1] * len(left) + [-1] * len(right)
    elements = sorted({e for atoms, _ in parsed for e in atoms})
    rows = [[s * atoms[e] for s, (atoms, _) in zip(signs, parsed)] for e in elements]
    rows.append([s * charge for s, (_, charge) in zip(signs, parsed)])
    space = sp.Matrix(rows).nullspace()
    if not space:
        raise ChemistryError("This equation cannot be balanced. Check the formulas")
    if len(space) > 1:
        raise ChemistryError("This equation can be balanced in more than one way")
    vector = space[0] / next(v for v in space[0] if v != 0)
    vector = vector * sp.ilcm(1, *[v.q for v in vector])
    numbers = [int(v) for v in vector / sp.igcd(*vector)]
    if any(n <= 0 for n in numbers):
        raise ChemistryError("This equation cannot be balanced. Check the formulas")
    result = list(zip(numbers, names))
    return result[:len(left)], result[len(left):]


def atom_count(side: list[tuple[int, str]]) -> tuple[Counter, int]:
    total, charge = Counter(), 0
    for n, name in side:
        atoms, one = parse_formula(name)
        charge += n * one
        for element, count in atoms.items():
            total[element] += n * count
    return total, charge


def write_equation(left: list[tuple[int, str]], right: list[tuple[int, str]]) -> str:
    return " -> ".join(" + ".join(f"{n if n > 1 else ''}{name}" for n, name in side) for side in (left, right))


def molar_mass(formula: str) -> Quantity:
    atoms, _ = parse_formula(formula)
    grams = sum(sp.Rational(str(MASSES[e])) * n for e, n in atoms.items())
    return Quantity(grams / 1000, _dims(kg=1, mol=-1), "g/mol")
