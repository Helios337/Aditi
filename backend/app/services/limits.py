"""A small daily allowance, so that open access cannot use up the AI key.

Counts live in memory: they start again when the server restarts, and each
server process keeps its own.
"""

from datetime import UTC, datetime


class DailyLimit:
    def __init__(self):
        self.day = None
        self.used: dict[str, int] = {}

    def take(self, *allowances: tuple[str, int]) -> bool:
        """Use one from every (name, daily limit). Uses none when any has run out."""
        today = datetime.now(UTC).date()
        if today != self.day:
            self.day, self.used = today, {}
        if any(self.used.get(name, 0) >= limit for name, limit in allowances):
            return False
        for name, _ in allowances:
            self.used[name] = self.used.get(name, 0) + 1
        return True


ai_questions = DailyLimit()
