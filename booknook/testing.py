"""Test-only endpoint. main.py adds it only when BOOKNOOK_TEST_MODE=1."""

from datetime import date

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict

from booknook import db

router = APIRouter(prefix="/test")


class Reset(BaseModel):
    model_config = ConfigDict(extra="forbid")

    today: date | None = None  # pin the app's date; leave out to use the real one


@router.post("/reset")
def reset(request: Request, options: Reset | None = None):
    clock = request.app.state.clock
    clock.pinned = options.today if options else None
    db.reset(request.app.state.settings.database_url, clock.today())
    return {"today": clock.today()}
