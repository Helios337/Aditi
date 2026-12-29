"""The practice, class and sign-in routes, with a fake database."""

import asyncio
import json
import re
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import auth
from app.main import app
from app.mathcore.teach import build
from app.routes import classes, practice
from app.services import worker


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
    for module in (auth, classes, practice):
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


def test_the_similar_question_is_never_the_same_one(client, monkeypatch):
    seeds = iter([1, 1, 2, 3, 4, 5, 6, 7, 8, 9])
    monkeypatch.setattr("app.mathcore.teach.random.randint", lambda *_: next(seeds))
    first = client.post("/api/check", json={"lines": WRONG}).json()["practice"]["question"]
    k, m = re.fullmatch(r"(\d+)x\^2 = (\d+)x", first).groups()
    # The second draw gives the same question again, written here with other spacing.
    again = client.post("/api/check", json={"lines": [f"{k}x^2={m}x", f"x = {int(m) // int(k)}"]}).json()
    assert again["practice"]["question"] != first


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


def test_slow_maths_is_stopped(monkeypatch):
    import time

    monkeypatch.setattr(worker, "TIME_LIMIT_SECONDS", 1)

    async def run():
        with pytest.raises(worker.MathTimeout):
            await worker.run_math(time.sleep, 30)
        return await worker.run_math(abs, -3)  # a new worker takes over

    assert asyncio.run(run()) == 3
    worker.stop_workers()
