"""Everything the app reads from the environment."""

import os
from dataclasses import dataclass

KNOWN_BUGS = frozenset(
    {"slow-list", "double-borrow", "off-by-one-due", "dead-link", "moved-button"}
)

# A demo-only password for a database that only listens on your own machine.
DEFAULT_DATABASE_URL = "postgresql://booknook:demo-only-not-a-secret@127.0.0.1:54329/booknook"


@dataclass(frozen=True)
class Settings:
    database_url: str = DEFAULT_DATABASE_URL
    test_mode: bool = False
    bugs: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        unknown = self.bugs - KNOWN_BUGS
        if unknown:
            raise ValueError(
                f"Unknown name in BOOKNOOK_BUGS: {', '.join(sorted(unknown))}. "
                f"Known names: {', '.join(sorted(KNOWN_BUGS))}."
            )

    @classmethod
    def from_env(cls) -> "Settings":
        names = os.environ.get("BOOKNOOK_BUGS", "").split(",")
        return cls(
            database_url=os.environ.get("BOOKNOOK_DATABASE_URL", DEFAULT_DATABASE_URL),
            test_mode=os.environ.get("BOOKNOOK_TEST_MODE") == "1",
            bugs=frozenset(name.strip() for name in names if name.strip()),
        )
