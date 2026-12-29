"""Print the accuracy figures quoted in the README: python -m tests.accuracy"""

from app.mathcore.checker import check_working
from app.mathcore.plan import match_option, run_plan
from tests.development import DEVELOPMENT
from tests.heldout import HELD_OUT
from tests.jee_plans import JEE_PLANS


def main() -> None:
    for name, cases in (("Development", DEVELOPMENT), ("Held-out", HELD_OUT)):
        lines = causes = labelled = false_alarms = 0
        for working, wrong, cause in cases:
            report = check_working(working)
            lines += report["first_wrong"] == wrong
            false_alarms += wrong is None and report["first_wrong"] is not None
            if wrong:
                labelled += 1
                causes += (report["misconception"] or {}).get("id") == cause
        print(f"{name}: right line {lines}/{len(cases)}, right cause {causes}/{labelled}, "
              f"correct work marked wrong {false_alarms}")
    solved = 0
    for _, _, plan, answer in JEE_PLANS:
        result = run_plan(plan)
        solved += result.verified and match_option(result.value, {"A": answer})[0] == "A"
    print(f"JEE-style plans solved and checked: {solved}/{len(JEE_PLANS)}")


if __name__ == "__main__":
    main()
