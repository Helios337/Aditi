import re

LATEX_TO_SYMPY = {
    r"\\sqrt": "sqrt",
    r"\\pi": "pi",
    r"\\infty": "oo",
    r"\\cdot": "*",
    r"\\times": "*",
    r"\\left": "",
    r"\\right": "",
    r"\\,": "",
    r"\\;": "",
    r"\\!": "",
    r"\\text": "",
    r"\\mathrm": "",
}


# \frac{a}{b}, where a and b hold no further braces
FRACTION = re.compile(r"\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}")
ROOT = re.compile(r"\\sqrt\s*\{([^{}]*)\}")


def _replace_nested(text: str) -> str:
    """Turn LaTeX fractions and roots into plain maths, from the inside out."""
    previous = None
    while text != previous:
        previous = text
        text = ROOT.sub(r"sqrt(\1)", text)
        text = FRACTION.sub(r"((\1)/(\2))", text)
    return text


def normalize_for_sympy(expression: str) -> str:
    text = expression.strip()
    text = text.replace("$", "")
    text = text.replace("^", "**")
    text = _replace_nested(text)
    for latex, replacement in LATEX_TO_SYMPY.items():
        text = re.sub(latex, replacement, text)
    text = re.sub(r"\{([^}]*)\}", r"(\1)", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()
