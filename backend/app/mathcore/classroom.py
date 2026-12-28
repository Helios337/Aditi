"""Turn a class's attempts into what a teacher needs for the next lesson."""

import random
from collections import Counter, defaultdict
from functools import lru_cache

from app.mathcore.checker import check_working
from app.mathcore.misconceptions import CATALOGUE
from app.mathcore.teach import TEMPLATES, build

# Accuracy slips are not a wrong idea, so they never lead the lesson plan.
SLIPS = {"sign_slip", "arithmetic_slip"}


def summarise(attempts: list[dict], names: dict[str, str]) -> dict:
    """``attempts`` need student_id, verdict, misconception, lines and first_wrong."""
    by_mistake: dict[str, list[dict]] = defaultdict(list)
    by_student: dict[str, list[dict]] = defaultdict(list)
    for a in attempts:
        by_student[a["student_id"]].append(a)
        if a.get("misconception") in CATALOGUE:
            by_mistake[a["misconception"]].append(a)

    mistakes = []
    for key, items in by_mistake.items():
        info = CATALOGUE[key]
        example = items[0]
        students = {a["student_id"] for a in items}
        mistakes.append({
            "id": key, "name": info.name, "topic": info.topic, "idea": info.idea, "hint": info.hint,
            "students": len(students), "times": len(items),
            "who": sorted(names.get(s, "Student") for s in students),
            "example": {"lines": example["lines"], "wrong_line": example.get("first_wrong")},
        })
    mistakes.sort(key=lambda m: (m["id"] in SLIPS, -m["students"], -m["times"], m["name"]))

    students = []
    for student_id, name in names.items():
        mine = by_student.get(student_id, [])
        found = Counter(a["misconception"] for a in mine if a.get("misconception") in CATALOGUE)
        repeated = found.most_common(1)
        students.append({
            "name": name, "attempts": len(mine), "correct": sum(a["verdict"] == "correct" for a in mine),
            "focus": CATALOGUE[repeated[0][0]].name if repeated else None,
            "repeats": repeated[0][1] if repeated else 0,
        })
    students.sort(key=lambda s: (-s["repeats"], s["name"]))
    return {
        "students": students, "misconceptions": mistakes, "attempts": len(attempts),
        "correct": sum(a["verdict"] == "correct" for a in attempts), "starter": _starter(mistakes),
    }


def _starter(mistakes: list[dict]) -> dict | None:
    """A five-minute opening task on the most widespread wrong idea."""
    for m in mistakes:
        if m["id"] in TEMPLATES:
            puzzle = build(f"{m['id']}-{m['times'] * 37 + 11}")
            return {"misconception": m["name"], "title": puzzle.title, "lines": puzzle.lines,
                    "wrong_line": puzzle.wrong_line, "ask": m["hint"]}
    return None


_SAMPLE_NAMES = ["Asha", "Dev", "Farah", "Imran", "Isha", "Kabir", "Leela", "Manav", "Nisha", "Omkar", "Pooja", "Ravi"]


@lru_cache(maxsize=1)
def sample_class() -> dict:
    """An invented class. The names are made up; the diagnosis is the real checker's."""
    rng = random.Random(7)
    common = ["chain_rule"] * 6 + ["lost_root_division"] * 5 + ["inequality_flip"] * 3 + [
        "product_rule", "dropped_negative_root", "abs_ignored", "log_rules", "extraneous_root"]
    names = {f"s{i}": name for i, name in enumerate(_SAMPLE_NAMES)}
    attempts = []
    for student in names:
        for _ in range(rng.randint(2, 5)):
            puzzle = build(f"{rng.choice(common)}-{rng.randint(1, 9999)}")
            lines = puzzle.lines if rng.random() < 0.7 else ["x^2 - 5x + 6 = 0", "(x - 2)(x - 3) = 0", "x = 2 or x = 3"]
            report = check_working(lines)
            attempts.append({"student_id": student, "lines": lines, "verdict": report["verdict"],
                             "first_wrong": report["first_wrong"],
                             "misconception": (report["misconception"] or {}).get("id")})
    return {**summarise(attempts, names), "name": "Sample class 11-B", "sample": True}
