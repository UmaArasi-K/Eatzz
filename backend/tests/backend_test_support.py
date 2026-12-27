"""Shared helpers: an app on a temporary SQLite database with a fixed test secret."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from app.config import Settings

TEST_JWT_SECRET = "test-only-secret-that-is-long-enough-for-hs256"


class AdjustableClock:
    """Real time plus an offset that a test can move forward."""

    def __init__(self) -> None:
        self.offset = timedelta()

    def __call__(self) -> datetime:
        return datetime.now(UTC) + self.offset

    def advance(self, seconds: float) -> None:
        self.offset += timedelta(seconds=seconds)


def build_test_settings(directory: Path, **overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "database_url": f"sqlite:///{(directory / 'test.db').as_posix()}",
        "jwt_secret": TEST_JWT_SECRET,
        "frontend_dist_dir": directory / "no-frontend",
        "order_stage_seconds": 30,
        "confirmation_ttl_seconds": 600,
        "demo_user_password": "eatzz-demo-2026",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)
