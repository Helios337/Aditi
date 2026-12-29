"""Ask a question: the solver without AI, and the full flow with a pretend AI model."""

import json

import httpx
import pytest

from app.config import get_settings
from app.mathcore.answers import mentions, same_answer
from app.mathcore.chemistry import ChemistryError, balance, molar_mass, write_equation
from app.mathcore.plan import PlanError, match_option, run_plan
from app.mathcore.quick import basic_lesson, read, starting_line
from app.mathcore.units import UnitError, parse_quantity, parse_unit
from app.routes import ask as ask_route
from app.services import llm, openrouter_client
from app.services.limits import DailyLimit
from tests.test_api import as_user, client, database  # noqa: F401  (fixtures)


@pytest.mark.parametrize("question, answer", [
    ("24 x 15", "360"), ("What is 3/4 + 1/2?", "5/4"), ("15% of 240", "36"), ("0.1 + 0.2 = ?", "0.3"),
    ("2 + 3 × 4 - (6-2)^2", "-2"), ("1,50,000 ÷ 5", "30000"), ("sin(30°)", "1/2"),
    ("Solve 2x + 3 = 11", "x = 4"), ("solve x^2 - 5x + 6 = 0", "x = 2 or x = 3"), ("x^2 = 5x", "x = 0 or x = 5"),
    ("x^2 + x + 1 = 0", "no real solution"), ("x + y = 5, x - y = 1", "x = 3, y = 2"),
    ("t^2 > 4", "t < -2 or t > 2"), ("factorise x^2 + 5x + 6", "(x + 2)(x + 3)"),
    ("differentiate x^3", "3x^2"), ("integrate x^2 from 0 to 1", "1/3"), ("lim x->0 sin(3x)/x", "3"),
    ("Balance: Fe + O2 -> Fe2O3", "4Fe + 3O2 -> 2Fe2O3"), ("molar mass of Ca(OH)2", "74.09 g/mol"),
])
def test_typed_questions_need_no_ai(question, answer):
    quick = read(question)
    lesson = basic_lesson(quick.plan)
    assert lesson["answer"] == answer
    assert run_plan(quick.plan).verified
    assert len(lesson["hints"]) == 3 and lesson["steps"]


@pytest.mark.parametrize("question", [
    "What is photosynthesis?", "hi", "F = ma", "F = MA", "sin(x) = 1/2", "sin(30)", "x^2 + 5x", "5", "1/0", "who is a king",
    "A car starts from rest and accelerates at 2 m/s^2 for 5 s. Find v", "", "__import__('os')", "2 = 3",
])
def test_other_questions_are_left_to_the_ai(question):
    assert read(question) is None


def test_an_identity_has_no_single_answer():
    with pytest.raises(PlanError, match="every value"):
        run_plan(read("3x = 3x").plan)


def test_steps_do_not_change_the_answer():
    steps = basic_lesson(read("2 + 3 × 4 - (6-2)^2").plan)["steps"]
    assert [s["text"] for s in steps][-1] == "14 - 16 = -2"


@pytest.mark.parametrize("equation, balanced", [
    ("KMnO4 + HCl -> KCl + MnCl2 + H2O + Cl2", "2KMnO4 + 16HCl -> 2KCl + 2MnCl2 + 8H2O + 5Cl2"),
    ("MnO4^- + Fe^2+ + H^+ → Mn^2+ + Fe^3+ + H2O", "MnO4^- + 5Fe^2+ + 8H^+ -> Mn^2+ + 5Fe^3+ + 4H2O"),
    ("C2H6(g) + O2(g) = CO2(g) + H2O(l)", "2C2H6(g) + 7O2(g) -> 4CO2(g) + 6H2O(l)"),
])
def test_equations_are_balanced(equation, balanced):
    assert write_equation(*balance(equation)) == balanced


@pytest.mark.parametrize("equation", ["H2 -> O2", "H2 + O2", "Xx + O2 -> XxO2", "Fe3+ + e -> Fe", "H2O2 + KMnO4 -> MnO2 + KOH + O2 + H2O"])
def test_impossible_equations_are_refused(equation):
    with pytest.raises(ChemistryError):
        balance(equation)


def test_molar_mass_of_a_crystal():
    assert float(molar_mass("CuSO4.5H2O").number) == pytest.approx(249.68, abs=0.02)


def test_units():
    assert parse_unit("km/h") == parse_unit("kmph") and parse_unit("km/h")[1] == parse_unit("m/s")[1]
    assert parse_unit("J/(mol K)")[1] == parse_unit("J mol^-1 K^-1")[1]
    assert float(parse_quantity("1.6 x 10^-19 C").si) == pytest.approx(1.6e-19)
    with pytest.raises(UnitError):
        parse_unit("apples")


def formula(expr, values, unit):
    return {"op": "formula", "expr": expr, "values": values, "unit": unit}


@pytest.mark.parametrize("plan, text", [
    ([formula("u + a t", {"u": "0 m/s", "a": "2 m/s^2", "t": "5 s"}, "m/s")], "10 m/s"),
    ([formula("u + a t", {"u": "36 km/h", "a": "2 m/s^2", "t": "5 s"}, "km/h")], "72 km/h"),
    ([formula("u^2 sin(2A)/g", {"u": "20 m/s", "A": "45 degree", "g": "10 m/s^2"}, "m")], "40 m"),
    ([formula("h c/L", {"h": "6.626e-34 J s", "c": "3e8 m/s", "L": "500 nm"}, "J")], "3.976 x 10^-19 J"),
    ([formula("n R T/V", {"n": "2 mol", "R": "8.314 J/(mol K)", "T": "300 K", "V": "10 L"}, "kPa")], "498.8 kPa"),
    ([{"op": "molar_mass", "formula": "H2O"}, formula("m/M", {"m": "36 g", "M": "r_1"}, "mol")], "1.998 mol"),
])
def test_formulas_with_units(plan, text):
    result = run_plan(plan)
    assert (result.text, result.verified) == (text, True)


@pytest.mark.parametrize("step", [
    formula("u + a/t", {"u": "0 m/s", "a": "2 m/s^2", "t": "5 s"}, "m/s"),  # wrong formula
    formula("m g h", {"m": "2 kg", "g": "9.8", "h": "5 m"}, "J"),  # a constant without its unit
    formula("m v", {"m": "2 kg", "v": "3 m/s"}, "N"),
    formula("m v", {"m": "2 kg"}, "kg m/s"),
])
def test_a_formula_with_wrong_units_is_refused(step):
    with pytest.raises((UnitError, PlanError)):
        run_plan([step])


def test_the_nearest_option_wins():
    value = run_plan([formula("g", {"g": "9.8 m/s^2"}, "m/s^2")]).value
    assert match_option(value, {"A": "9.8 m/s^2", "B": "9.9 m/s^2", "C": "10 m/s"}) == ("A", True)
    assert match_option(value, {"A": "4 m/s^2", "B": "5 m/s^2"}) == (None, True)
    assert match_option(value, {"A": "It rises", "B": "It falls"}) == (None, False)


@pytest.mark.parametrize("a, b, same", [
    ("20 m/s", "72 km/h", True), ("20 m/s", "20 m", False), ("(B) 4", "B", True), ("(B) 4", "(C) 5", False),
    ("12", "12 apples", True), ("45", "Rs. 45", True), ("2, 3", "x = 3 or x = 2", True), ("2, 3", "x = 2", False),
    ("7", "8", False), ("5*x", "5x", True), ("150000", "1,50,000", True), ("1.6 x 10^-19", "3 x 10^-20", False),
    ("2*x*sin(x) + x^2*cos(x)", "dy/dx = 2x sin x + x^2 cos x", True), ("Mitochondria", "mitochondria.", True),
    ("Chlorophyll absorbs light", "Plants use chlorophyll", None), ("A cell is alive", "B", None),
    ("4Fe + 3O2 -> 2Fe2O3", "3O2 + 4Fe -> 2Fe2O3", True), ("4Fe + 3O2 -> 2Fe2O3", "2Fe + 3O2 -> 2Fe2O3", False),
])
def test_same_answer(a, b, same):
    assert same_answer(a, b) is same


@pytest.mark.parametrize("sentence, result, stated", [
    ("The car reaches 10 m/s after 5 s.", "10 m/s", True), ("It reaches 10 m/s and covers 25 m.", "speed = 10 m/s, distance = 25 m", True),
    ("It reaches 36 km/h.", "10 m/s", True), ("It covers 25 m.", "10 m/s", False), ("It is fast.", "10 m/s", False),
    ("Ravi has 10 mangoes now", "10", True), ("x^10 grows", "10", False),
    ("It has 1.6 x 10^-19 C of charge", "1.602 x 10^-19 C", True), ("(B) 40 m", "(B) 40 m", True),
])
def test_mentions(sentence, result, stated):
    assert mentions(sentence, result) is stated


def test_working_can_go_on_in_the_checker():
    assert starting_line(read("differentiate x^3").plan) == ("y = x^3", "differentiate")
    assert starting_line(read("Fe + O2 -> Fe2O3").plan) is None


# --- the API -------------------------------------------------------------------------


@pytest.fixture
def model(monkeypatch, database):  # noqa: F811
    """A pretend AI model. Fill ``model.replies``; every request is kept in ``model.asked``."""

    class Model:
        replies: list = []
        asked: list = []

    fake = Model()
    fake.replies, fake.asked = [], []

    def complete(**request):
        fake.asked.append(json.dumps(request["messages"]))
        reply = fake.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return json.dumps(reply)

    monkeypatch.setattr(get_settings(), "openrouter_api_key", "k")
    monkeypatch.setattr(llm, "openrouter_chat_completion", complete)
    monkeypatch.setattr(llm, "openrouter_web_completion", lambda **request: (complete(**request), PAGES))
    monkeypatch.setattr(ask_route, "get_supabase", lambda: database)
    monkeypatch.setattr(ask_route, "ai_questions", DailyLimit())
    return fake


def lesson(answer, **extra):
    return {"answer": answer, "hints": ["h1", "h2", "h3"], "steps": [{"text": "s1", "why": "w1"}, {"text": "s2", "why": "w2"}],
            "trap": "t", "practice": "p", **extra}


PAGES = [{"url": "https://ncert.nic.in/a", "title": "NCERT", "excerpt": "Chlorophyll is green."}]
LEAVES = "Why do most leaves look green?"


def check(verdict="correct", supported=True, problem=None, reason="Because."):
    return {"question_problem": problem, "verdict": verdict, "supported": supported, "reason": reason}


def ask(client, question, level="auto", **kwargs):  # noqa: F811
    return client.post("/api/ask", json={"question": question, "level": level}, **kwargs)


CAR = "A car starts from rest and speeds up at 2 m/s^2 for 5 s. How fast is it going?"
CAR_PLAN = {"subject": "Physics", "topic": "Motion", "llm_answer": "10 m/s",
            "plan": [formula("u + a t", {"u": "0 m/s", "a": "2 m/s^2", "t": "5 s"}, "m/s")]}


def test_typed_maths_works_with_no_ai_key(client, database):  # noqa: F811
    body = ask(client, "Solve x^2 - 5x + 6 = 0").json()
    assert (body["flag"], body["answer"], body["used_ai"]) == ("verified", "x = 2 or x = 3", False)
    assert body["work"] == {"line": "x^2 - 5x + 6 = 0", "task": "solve"}
    assert "questions" not in database.tables


def test_word_questions_say_that_ai_is_missing(client):  # noqa: F811
    reply = ask(client, CAR)
    assert reply.status_code == 503 and "OPENROUTER_API_KEY" in reply.json()["detail"]
    assert client.get("/health").json()["ai"] is False


def test_physics_question_is_calculated_and_taught(client, model):  # noqa: F811
    model.replies = [CAR_PLAN, lesson("The car reaches 10 m/s")]
    body = ask(client, CAR, "11").json()
    assert (body["flag"], body["answer"], body["subject"]) == ("verified", "The car reaches 10 m/s", "physics")
    assert "What was checked: 10 m/s." in body["note"]
    assert body["steps"][0] == {"text": "s1", "why": "w1"} and len(body["hints"]) == 3
    assert "Class 11" in model.asked[0] and "Class 11" in model.asked[1]


def test_every_part_of_a_question_is_calculated(client, model):  # noqa: F811
    values = {"u": "0 m/s", "a": "2 m/s^2", "t": "5 s"}
    plan = [{**formula("u + a t", values, "m/s"), "label": "speed"},
            {**formula("u t + a t^2/2", values, "m"), "label": "distance"}]
    model.replies = [{**CAR_PLAN, "plan": plan, "llm_answer": "10 m/s, 25 m"}, lesson("It reaches 10 m/s and covers 25 m.")]
    body = ask(client, CAR + " How far?").json()
    assert body["flag"] == "verified" and "speed = 10 m/s, distance = 25 m" in body["note"]


def test_a_lesson_that_ignores_the_calculation_is_not_checked(client, model):  # noqa: F811
    model.replies = [CAR_PLAN, lesson("It depends on how strong the engine is.")]
    body = ask(client, CAR).json()
    assert (body["flag"], body["answer"]) == ("unverified", "10 m/s")


def test_a_wrong_formula_is_sent_back_once(client, model):  # noqa: F811
    broken = {**CAR_PLAN, "plan": [formula("u + a/t", CAR_PLAN["plan"][0]["values"], "m/s")]}
    model.replies = [broken, CAR_PLAN, lesson("10 m/s")]
    assert ask(client, CAR).json()["flag"] == "verified"
    assert "units of" in model.asked[1]


def test_fact_question_is_never_called_verified(client, model):  # noqa: F811
    first = {"subject": "biology", "topic": "Cells", "plan": [], "llm_answer": "Mitochondria"}
    model.replies = [first, lesson("Mitochondria")]
    body = ask(client, "Which organelle makes most of the ATP?").json()
    assert body["flag"] == "unverified" and "Two separate" in body["note"]
    assert "Mitochondria" not in model.asked[1]  # the second attempt must be independent

    model.replies = [{**first, "llm_answer": "It is where cells respire."}, lesson("It makes ATP from glucose.")]
    assert "textbook" in ask(client, "What does a mitochondrion do?").json()["note"]


@pytest.mark.parametrize("result, sentence, stated", [
    ("1/6", "1/6. The curves meet at x = 0 and x = 1, and on that interval x is above x^2.", True),
    ("1/6", "Intersections: x^2 = x gives x = 0, 1. Area = 1/2 - 1/3 = 1/6", True),
    ("10 m/s", "The speed at the bottom is 10 m/s. Energy conservation gives v = sqrt(2gh) = 10 m/s", True),
    ("2", "The pH of 0.01 M HCl is 2.", True),
    ("2 ohm", "2 ohm. For parallel resistors, 1/R = 1/6 + 1/3 = 1/2", True),
    ("1/6", "The curves meet at x = 0 and x = 1, so the area is 1/3", False),
    ("2", "The pH of 0.02 M HCl is 1.7", False),
    ("1/6", "The curves meet at two points and the area is 11/6, or 1/60", False),
])
def test_an_explained_answer_is_not_a_different_answer(result, sentence, stated):
    assert mentions(sentence, result) is stated
    for same in (same_answer(result, sentence), same_answer(sentence, result)):
        assert same is not False if stated else same is not True


def test_a_missing_solution_is_still_a_different_answer():
    assert same_answer("x = 5", "x = 0 or x = 5") is False


@pytest.mark.parametrize("reply, flag, note", [
    (check(), "verified", "web pages below"),
    (check(supported=False), "unverified", "did not confirm"),
    (check("wrong", reason="It is chlorophyll."), "needs_review", "It is chlorophyll."),
    (check("unsure"), "unverified", "could not be checked"),
    (check(problem="The figure is missing."), "needs_review", "The figure is missing."),
    (RuntimeError("OpenRouter API error 500"), "unverified", "could not be checked"),
])
def test_up_to_class_10_the_web_answers_and_a_second_model_checks(client, model, reply, flag, note):  # noqa: F811
    model.replies = [lesson("Chlorophyll", subject="Biology", topic="Leaves"), reply]
    body = ask(client, LEAVES, "7").json()
    assert body["flag"] == flag and note in body["note"]
    assert body["checked_by"] == ("web" if flag == "verified" else None)
    assert (body["subject"], body["sources"]) == ("biology", [{"url": "https://ncert.nic.in/a", "title": "NCERT"}])
    assert "Chlorophyll is green." in model.asked[1]  # the check sees the pages, not only the answer


@pytest.mark.parametrize("level, calls", [("kg", 2), ("10", 2), ("11", 3), ("12", 3), ("jee", 3), ("neet", 3), ("auto", 3)])
def test_the_class_decides_how_a_question_is_answered(client, model, level, calls):  # noqa: F811
    plan = {"subject": "biology", "plan": [], "llm_answer": "Carotene"}
    model.replies = [lesson("Chlorophyll"), check()] if calls == 2 else [plan, lesson("Chlorophyll"), check()]
    body = ask(client, LEAVES, level).json()
    assert len(model.asked) == calls and bool(body["sources"]) == (calls == 2)


def test_typed_maths_is_calculated_in_every_class(client, model):  # noqa: F811
    model.replies = [lesson("360")]
    assert ask(client, "24 x 15", "4").json()["checked_by"] == "calculation"


def test_two_answers_in_words_are_compared_by_a_checking_model(client, model):  # noqa: F811
    model.replies = [{"subject": "biology", "plan": [], "llm_answer": "Chlorophyll"}, lesson("Carotene"),
                     check("wrong", reason="The pigment is chlorophyll.")]
    body = ask(client, LEAVES, "neet").json()
    assert body["flag"] == "needs_review" and "The pigment is chlorophyll." in body["note"]


def test_a_web_answer_is_not_saved_as_calculated(client, model, database):  # noqa: F811
    model.replies = [lesson("Chlorophyll"), check()]
    ask(client, LEAVES, "7", headers=as_user("asha"))
    row = database.tables["questions"][0]
    assert (row["confidence_flag"], row["verified"], row["solver_used"]) == ("verified", False, "llm_only")


def test_only_web_links_are_kept_as_sources(monkeypatch):
    notes = [{"url_citation": {"url": url, "title": "t", "content": "c"}}
             for url in ("javascript:alert(1)", "https://www.a.in/x", "https://www.a.in/x")]
    reply = {"choices": [{"message": {"content": "{}", "annotations": notes}}]}
    monkeypatch.setattr(openrouter_client.httpx, "post", lambda *_, **__: httpx.Response(200, json=reply))
    monkeypatch.setattr(get_settings(), "openrouter_api_key", "k")
    _, pages = openrouter_client.openrouter_web_completion(model="m", messages=[])
    assert [(page["url"], page["title"]) for page in pages] == [("https://www.a.in/x", "a.in: t")]


def test_two_different_answers_are_flagged(client, model):  # noqa: F811
    model.replies = [{"subject": "chemistry", "plan": [], "llm_answer": "(A) sp3"}, lesson("(C) sp2")]
    body = ask(client, "Which hybridisation?").json()
    assert body["flag"] == "needs_review" and "(A) sp3" in body["note"] and "(C) sp2" in body["note"]

    model.replies = [{**CAR_PLAN, "llm_answer": "20 m/s"}, lesson("10 m/s")]
    assert ask(client, CAR).json()["flag"] == "needs_review"


def test_calculation_wins_over_a_slip_in_the_lesson(client, model):  # noqa: F811
    model.replies = [lesson("x = 7")]
    body = ask(client, "2x + 3 = 11").json()
    assert (body["flag"], body["answer"]) == ("verified", "x = 4")
    assert "s1" not in body["steps"][0]["text"]


def test_a_failing_ai_does_not_lose_a_calculated_answer(client, model):  # noqa: F811
    model.replies = [RuntimeError("OpenRouter API error 500")]
    assert ask(client, "24 x 15").json()["answer"] == "360"
    model.replies = [CAR_PLAN, RuntimeError("OpenRouter API error 500")]
    assert ask(client, CAR).json()["answer"] == "10 m/s"
    model.replies = [RuntimeError("OpenRouter API error 500")]
    assert ask(client, CAR).status_code == 503


def test_guests_have_a_daily_allowance(client, model, monkeypatch):  # noqa: F811
    monkeypatch.setattr(get_settings(), "guest_questions_per_day", 1)
    model.replies = [CAR_PLAN, lesson("10 m/s")] * 2
    assert ask(client, CAR).status_code == 200
    assert ask(client, CAR).status_code == 429
    assert ask(client, "24 x 15").json()["answer"] == "360"  # typed maths costs nothing
    assert ask(client, CAR, headers=as_user("asha")).status_code == 200


def test_signed_in_questions_are_kept(client, model, database):  # noqa: F811
    model.replies = [CAR_PLAN, lesson("10 m/s")]
    ask(client, CAR, "11", headers=as_user("asha"))
    row = database.tables["questions"][0]
    assert (row["student_id"], row["level"], row["final_answer"]) == ("asha", "11", "10 m/s")
    assert row["answer"]["steps"]


def test_bad_requests(client):  # noqa: F811
    assert ask(client, "").status_code == 422
    assert ask(client, "2+2", "99").status_code == 422
    assert client.post("/api/read-question", files={"image": ("a.png", b"x", "image/png")}).status_code == 401


def test_photo_of_a_question_is_read_but_not_answered(client, model):  # noqa: F811
    model.replies = [{"text": "Find 1+1", "confidence": 0.9, "needs_diagram": False}]
    files = {"image": ("a.png", b"x", "image/png")}
    body = client.post("/api/read-question", files=files, headers=as_user("asha")).json()
    assert body == {"text": "Find 1+1", "confidence": 0.9, "needs_diagram": False}


def test_the_subject_of_a_photo_reaches_the_model(client, model):  # noqa: F811
    files = {"image": ("a.png", b"x", "image/png")}
    model.replies = [{"text": "Balance it", "confidence": 0.9}, lesson("Done"), check()]
    reply = client.post("/api/read-question", files=files, data={"subject": "chemistry"}, headers=as_user("asha"))
    assert reply.status_code == 200
    body = client.post("/api/ask", json={"question": "Why does iron rust?", "level": "8", "subject": "chemistry"}).json()
    assert body["subject"] == "chemistry"
    assert "subject is chemistry" in model.asked[0] and "subject is chemistry" in model.asked[1]
    bad = client.post("/api/read-question", files=files, data={"subject": "magic"}, headers=as_user("asha"))
    assert bad.status_code == 422
