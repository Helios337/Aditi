"""The API with a fake database and a fake AI model."""

import asyncio
import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import auth
from app.main import app
from app.mathcore.teach import build
from app.routes import classes, practice
from app.services import llm, pipeline, worker


class FakeTable:
    def __init__(self, rows):
        self.rows, self.filters, self.action, self.payload = rows, [], "select", None

    def select(self, *_):
        return self

    def insert(self, row):
        self.action, self.payload = "insert", {"id": str(uuid4()), "created_at": "2026-12-28T12:00:00+00:00",
                                                "joined_at": "2026-12-28T10:00:00+00:00", **row}
        return self

    upsert = insert

    def update(self, row):
        self.action, self.payload = "update", row
        return self

    def eq(self, key, value):
        self.filters.append(lambda r: str(r.get(key)) == str(value))
        return self

    def in_(self, key, values):
        self.filters.append(lambda r: r.get(key) in values)
        return self

    def order(self, *_, **__):
        return self

    limit = order

    def execute(self):
        if self.action == "insert":
            self.rows.append(self.payload)
            return SimpleNamespace(data=[self.payload])
        found = [r for r in self.rows if all(f(r) for f in self.filters)]
        if self.action == "update":
            for r in found:
                r.update(self.payload)
        return SimpleNamespace(data=found)


class FakeSupabase:
    def __init__(self):
        self.tables = {}
        self.auth = SimpleNamespace(get_user=self.get_user)

    def table(self, name):
        return FakeTable(self.tables.setdefault(name, []))

    @staticmethod
    def get_user(token):
        if token == "bad":
            raise ValueError("bad token")
        return SimpleNamespace(user=SimpleNamespace(id=token, email=f"{token}@example.com"))


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def database(monkeypatch):
    fake = FakeSupabase()
    for module in (auth, classes, practice, pipeline):
        monkeypatch.setattr(module, "get_supabase", lambda: fake)
    return fake


def as_user(name):
    return {"Authorization": f"Bearer {name}"}


WRONG = ["x^2 = 5x", "x = 5"]


def test_check_works_without_an_account(client, database):
    body = client.post("/api/check", json={"lines": WRONG}).json()
    assert body["first_wrong"] == 2
    assert body["misconception"]["id"] == "lost_root_division"
    assert body["practice"]["question"]
    assert "attempts" not in database.tables


def test_check_rejects_bad_input(client):
    assert client.post("/api/check", json={"lines": ["x = 1"]}).status_code == 422
    assert client.post("/api/check", json={"lines": ["__import__('os')", "x"]}).status_code == 422
    assert client.post("/api/check", json={"lines": ["hello world", "again words"]}).status_code == 422


def test_teach_flow(client):
    puzzle = client.get("/api/teach", params={"level": "JEE Main"}).json()
    assert "wrong_line" not in puzzle and "misconception" not in puzzle
    answer = build(puzzle["id"])

    def say(**fields):
        return client.post("/api/teach", json={"id": puzzle["id"], **fields}).json()

    assert not say(line=1)["correct"]
    found = say(line=answer.wrong_line)
    assert found["correct"] and len(found["reasons"]) == 4
    other = next(r["id"] for r in found["reasons"] if r["id"] != answer.misconception)
    assert not say(line=answer.wrong_line, reason=other)["correct"]
    assert say(line=answer.wrong_line, reason=answer.misconception)["correct"]
    assert not say(line=answer.wrong_line, fix=answer.lines[answer.wrong_line - 1])["correct"]
    assert client.post("/api/teach", json={"id": "nope-1", "line": 2}).status_code == 404


def test_teacher_sees_only_their_own_class(client):
    room = client.post("/api/classes", json={"name": "11-B"}, headers=as_user("teacher")).json()
    before = {"lines": WRONG}
    client.post("/api/check", json=before, headers=as_user("student"))
    joined = client.post("/api/classes/join", headers=as_user("student"),
                         json={"code": room["join_code"].lower(), "display_name": "Asha"})
    assert joined.json() == {"name": "11-B"}
    client.post("/api/check", json=before, headers=as_user("student"))

    summary = client.get(f"/api/classes/{room['id']}", headers=as_user("teacher")).json()
    assert summary["misconceptions"][0]["id"] == "lost_root_division"
    assert summary["misconceptions"][0]["who"] == ["Asha"]
    assert summary["starter"]["lines"]
    assert "student" not in json.dumps(summary["students"])  # no account ids or emails

    assert client.get(f"/api/classes/{room['id']}", headers=as_user("other")).status_code == 404
    assert client.get(f"/api/classes/{room['id']}").status_code == 401
    assert client.post("/api/classes/join", headers=as_user("student"),
                       json={"code": "WRONGONE", "display_name": "A"}).status_code == 404


def test_work_done_before_joining_stays_private(client, database):
    room = client.post("/api/classes", json={"name": "C"}, headers=as_user("teacher")).json()
    client.post("/api/check", json={"lines": WRONG}, headers=as_user("student"))
    database.tables["attempts"][0]["created_at"] = "2026-12-01T00:00:00+00:00"
    client.post("/api/classes/join", json={"code": room["join_code"], "display_name": "A"}, headers=as_user("student"))
    assert client.get(f"/api/classes/{room['id']}", headers=as_user("teacher")).json()["attempts"] == 0


def test_sample_class_is_labelled(client):
    body = client.get("/api/sample-class").json()
    assert body["sample"] is True and body["misconceptions"]


def test_photo_reading_needs_an_account(client):
    files = {"image": ("a.png", b"x", "image/png")}
    assert client.post("/api/read-working", files=files).status_code == 401
    assert client.post("/api/read-working", files=files, headers=as_user("student")).status_code == 503  # no AI key


def _fake_model(monkeypatch, replies):
    monkeypatch.setattr(llm, "get_settings", lambda: SimpleNamespace(
        openrouter_api_key="k", openrouter_vision_model="v", openrouter_text_model="t"))
    calls = iter(replies)
    monkeypatch.setattr(llm, "openrouter_chat_completion", lambda **_: next(calls))


def _run_question(database):
    qid = uuid4()
    database.tables["questions"] = [{"id": str(qid)}]
    asyncio.run(pipeline.process_question(qid, b"img", "image/png"))
    worker.stop_workers()
    return database.tables["questions"][0]


def test_photo_question_from_reading_to_answer(monkeypatch, database):
    good = {"topic": "Limits", "question_type": "limit", "options": {"A": "2", "B": "4"},
            "plan": [{"op": "limit", "expr": "(x^2-4)/(x-2)", "point": "2"}]}
    _fake_model(monkeypatch, [
        json.dumps({"text": "Find the limit", "confidence": 0.95}),
        json.dumps({**good, "plan": [{"op": "limit", "expr": "(x^2-4"}]}),  # first plan is broken
        json.dumps(good),  # and is repaired with the error as feedback
        "1. Factorise. 2. Cancel.",
    ])
    row = _run_question(database)
    assert (row["status"], row["confidence_flag"], row["final_answer"]) == ("completed", "verified", "(B) 4")


def test_blurry_photo_does_not_show_an_answer(monkeypatch, database):
    _fake_model(monkeypatch, [
        json.dumps({"text": "Find 1+1", "confidence": 0.3}),
        json.dumps({"plan": [{"op": "evaluate", "expr": "1+1"}]}), "Explanation",
    ])
    row = _run_question(database)
    assert (row["confidence_flag"], row["final_answer"], row["verified"]) == ("needs_review", None, False)


def test_slow_maths_is_stopped(monkeypatch):
    import time

    monkeypatch.setattr(worker, "TIME_LIMIT_SECONDS", 1)

    async def run():
        with pytest.raises(worker.MathTimeout):
            await worker.run_math(time.sleep, 30)
        return await worker.run_math(abs, -3)  # a new worker takes over

    assert asyncio.run(run()) == 3
    worker.stop_workers()
