"""An admin checks an answer before a student may trust it."""

from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import auth
from app.config import get_settings
from app.main import app
from app.routes import admin, questions

client = TestClient(app)
STUDENT, ADMIN = "student@example.com", "admin@example.com"


class Supabase:
    """The few Supabase calls the API makes, on a list of rows. The sign-in token is the email address."""

    def __init__(self, rows, filters=(), change=None):
        self.rows, self.filters, self.change = rows, dict(filters), change
        self.auth = SimpleNamespace(
            get_user=lambda token: SimpleNamespace(user=SimpleNamespace(id=f"id of {token}", email=token))
        )

    def table(self, _name):
        return Supabase(self.rows)

    def select(self, *_):
        return self

    def limit(self, _count):
        return self

    def update(self, change):
        return Supabase(self.rows, self.filters, change)

    def eq(self, column, value):
        return Supabase(self.rows, {**self.filters, column: value}, self.change)

    def execute(self):
        found = [row for row in self.rows if all(row[key] == value for key, value in self.filters.items())]
        for row in found:
            row.update(self.change or {})
        return SimpleNamespace(data=[dict(row) for row in found])


@pytest.fixture
def row(monkeypatch):
    row = {
        "id": str(uuid4()), "student_id": f"id of {STUDENT}", "status": "completed", "final_answer": None,
        "explanation": "Look at the picture.", "confidence_flag": "needs_review", "verified": False,
        "reviewed": False, "error_message": None,
    }
    supabase = Supabase([row])
    for module in (auth, admin, questions):
        monkeypatch.setattr(module, "get_supabase", lambda: supabase)
    monkeypatch.setattr(get_settings(), "admin_emails", ADMIN)
    return row


def as_user(email):
    return {"Authorization": f"Bearer {email}"}


def review(question_id, **payload):
    return client.patch(f"/api/admin/questions/{question_id}/review", json=payload, headers=as_user(ADMIN))


def read(question_id, email):
    return client.get(f"/api/questions/{question_id}", headers=as_user(email))


def test_the_student_gets_the_answer_an_admin_wrote(row):
    assert review(row["id"], confidence_flag="verified", final_answer=" 14 ", explanation="Half of 4 x 7.").status_code == 200
    shown = read(row["id"], STUDENT).json()
    assert (shown["final_answer"], shown["explanation"]) == ("14", "Half of 4 x 7.")
    assert (shown["confidence_flag"], shown["reviewed"], shown["verified"]) == ("verified", True, False)


@pytest.mark.parametrize("payload", [{}, {"final_answer": "  "}])
def test_a_question_without_an_answer_cannot_be_approved(row, payload):
    before = dict(row)
    answer = review(row["id"], confidence_flag="verified", **payload)
    assert answer.status_code == 422 and "Add the answer" in answer.json()["detail"]
    assert row == before


def test_an_answer_can_be_held_back(row):
    row.update(final_answer="12", confidence_flag="unverified")
    assert review(row["id"], confidence_flag="needs_review").status_code == 200
    assert (row["final_answer"], row["confidence_flag"], row["reviewed"]) == (None, "needs_review", True)


def test_the_solver_mark_only_stays_with_the_answer_it_checked(row):
    row.update(final_answer="3", confidence_flag="verified", verified=True)
    review(row["id"])
    assert row["verified"] is True
    review(row["id"], final_answer="4")
    assert (row["final_answer"], row["verified"]) == ("4", False)


def test_an_answer_also_completes_a_question_that_failed(row):
    row.update(status="failed", error_message="The model is busy.")
    review(row["id"], confidence_flag="verified", final_answer="5")
    assert (row["status"], row["error_message"]) == ("completed", None)


@pytest.mark.parametrize("path", ["/api/questions", "/api/admin/questions"])
def test_sign_in_is_required(path):
    assert client.get(path).status_code == 401


def test_students_cannot_review(row):
    assert client.get("/api/admin/questions", headers=as_user(STUDENT)).status_code == 403
    answer = client.patch(
        f"/api/admin/questions/{row['id']}/review", json={"confidence_flag": "verified"}, headers=as_user(STUDENT)
    )
    assert answer.status_code == 403


def test_only_the_student_and_admins_can_open_a_question(row):
    assert read(row["id"], STUDENT).json()["can_review"] is False
    assert read(row["id"], ADMIN).json()["can_review"] is True
    assert read(row["id"], "other@example.com").status_code == 404
    assert read(uuid4(), ADMIN).status_code == 404
    assert review(uuid4(), confidence_flag="verified", final_answer="5").status_code == 404
