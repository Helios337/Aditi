"""Maths must also run on hosts that have no shared memory, with the same limits."""

import asyncio
import time

import pytest

from app.mathcore.checker import check_working
from app.mathcore.parser import MathParseError
from app.services import worker


@pytest.fixture(autouse=True)
def no_shared_memory(monkeypatch):
    def fail():
        raise OSError(38, "Function not implemented")

    monkeypatch.setattr(worker, "_pool", fail)


def test_maths_works_without_shared_memory():
    report = asyncio.run(worker.run_math(check_working, ["x^2 = 5x", "x = 5"], "auto"))
    assert report["first_wrong"] == 2


def test_errors_come_back_as_they_are():
    with pytest.raises(MathParseError):
        asyncio.run(worker.run_math(check_working, ["((", "x = 5"], "auto"))


def test_a_stuck_calculation_is_stopped(monkeypatch):
    monkeypatch.setattr(worker, "TIME_LIMIT_SECONDS", 1)
    started = time.monotonic()
    with pytest.raises(worker.MathTimeout):
        asyncio.run(worker.run_math(time.sleep, 30))
    assert time.monotonic() - started < 5
