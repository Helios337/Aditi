"""The demo account script must not publish passwords."""

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_script():
    spec = importlib.util.spec_from_file_location("seed", ROOT / "scripts" / "seed_demo_users.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_no_password_is_written_in_the_code():
    for name in ("scripts/seed_demo_users.py", "frontend/app/login/page.tsx"):
        assert not re.search(r"password\"?: *\"[^\"]+\"", (ROOT / name).read_text()), name


def test_passwords_come_from_the_environment_or_are_random(monkeypatch):
    seed = load_script()
    monkeypatch.setenv("DEMO_STUDENT_PASSWORD", "from-the-environment")
    monkeypatch.delenv("DEMO_ADMIN_PASSWORD", raising=False)
    student, admin = seed.demo_users()
    assert student["password"] == "from-the-environment"
    assert len(admin["password"]) >= 16
    assert admin["password"] != seed.demo_users()[1]["password"]
