"""The one place the app asks what day it is, so tests can choose the date."""

from datetime import UTC, date, datetime


class Clock:
    """Today's date in UTC, unless a test has pinned another one."""

    def __init__(self, pinned: date | None = None) -> None:
        self.pinned = pinned

    def today(self) -> date:
        return self.pinned or datetime.now(UTC).date()
