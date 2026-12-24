"""The pipeline and the API, with Supabase and OpenRouter replaced by stand-ins."""

import asyncio
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import auth
from app.main import app
from app.models import ProblemModel
from app.services import pipeline

client = TestClient(app)


def run_pipeline(monkeypatch, problem: ProblemModel) -> dict:
    """Process one question and return everything that would be saved for it."""
    saved: dict = {}

    async def read_image(*_):
        return "question text", 0.95, problem

    async def explain(**_):
        return "explanation"

    monkeypatch.setattr(pipeline, "_update_question", lambda _id, payload: saved.update(payload))
    monkeypatch.setattr(pipeline, "extract_and_model_from_image", read_image)
    monkeypatch.setattr(pipeline, "generate_explanation", explain)
    asyncio.run(pipeline.process_question(uuid4(), b"image", "image/png"))
    return saved


def problem(**extra) -> ProblemModel:
    return ProblemModel(
        subject="math", topic="algebra", question_type="solve_equation", sympy_expression="2*x = 6", **extra
    )


def test_solved_question_is_saved_as_verified(monkeypatch):
    saved = run_pipeline(monkeypatch, problem())
    assert saved["status"] == "completed"
    assert saved["confidence_flag"] == "verified" and saved["final_answer"] == "3"


def test_answer_is_held_back_when_review_is_needed(monkeypatch):
    saved = run_pipeline(monkeypatch, problem(needs_review_reason="Low OCR confidence"))
    assert saved["confidence_flag"] == "needs_review" and saved["final_answer"] is None


def test_a_guess_from_an_unclear_photo_is_held_back(monkeypatch):
    """The model's own answer used to be shown, even when the photo could not be read."""
    unclear = ProblemModel(
        subject="math", topic="geometry", question_type="other", llm_answer="12",
        needs_review_reason="The picture is blurry",
    )
    saved = run_pipeline(monkeypatch, unclear)
    assert (saved["confidence_flag"], saved["final_answer"], saved["verified"]) == ("needs_review", None, False)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


@pytest.mark.parametrize("path", ["/api/questions", "/api/admin/questions"])
def test_sign_in_is_required(path):
    assert client.get(path).status_code == 401


def test_students_cannot_open_the_review_queue(monkeypatch):
    user = SimpleNamespace(user=SimpleNamespace(id="1", email="student@example.com"))
    supabase = SimpleNamespace(auth=SimpleNamespace(get_user=lambda _token: user))
    monkeypatch.setattr(auth, "get_supabase", lambda: supabase)
    answer = client.get("/api/admin/questions", headers={"Authorization": "Bearer token"})
    assert answer.status_code == 403
