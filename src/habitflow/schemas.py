"""Pydantic request and response schemas for the HTTP API."""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
DEFAULT_EMOJI = "✅"
DEFAULT_COLOR = "#6366f1"


def _normalise_color(value: str) -> str:
    if not HEX_COLOR_RE.match(value):
        raise ValueError("color must be a hexadecimal value such as #6366f1")
    return value.lower()


class HabitCreate(BaseModel):
    """Payload for creating a habit."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(min_length=1, max_length=60, description="Display name of the habit.")
    emoji: str = Field(
        default=DEFAULT_EMOJI,
        min_length=1,
        max_length=8,
        description="A short emoji shown on the habit card.",
    )
    color: str = Field(
        default=DEFAULT_COLOR,
        description="Accent colour as a #rrggbb hex value.",
    )

    @field_validator("color")
    @classmethod
    def _validate_color(cls, value: str) -> str:
        return _normalise_color(value)


class HabitUpdate(BaseModel):
    """Payload for partially updating a habit. At least one field is required."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: Optional[str] = Field(default=None, min_length=1, max_length=60)
    emoji: Optional[str] = Field(default=None, min_length=1, max_length=8)
    color: Optional[str] = None
    archived: Optional[bool] = None

    @field_validator("color")
    @classmethod
    def _validate_color(cls, value: Optional[str]) -> Optional[str]:
        return None if value is None else _normalise_color(value)

    @model_validator(mode="after")
    def _validate_changes(self) -> "HabitUpdate":
        if not self.model_fields_set:
            raise ValueError("Provide at least one of: name, emoji, color, archived.")
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")
        return self

    def changes(self) -> dict[str, Any]:
        """Return only the fields the client actually sent."""
        return self.model_dump(exclude_unset=True)


class DayStatusOut(BaseModel):
    date: date
    checked: bool


class HabitStatsOut(BaseModel):
    current_streak: int
    longest_streak: int
    total_checkins: int
    checked_today: bool
    week_checkins: int
    completion_rate_30d: float


class HabitOut(BaseModel):
    id: int
    name: str
    emoji: str
    color: str
    created_on: date
    archived: bool
    created_at: datetime
    stats: HabitStatsOut
    recent: list[DayStatusOut]


class CheckinResult(BaseModel):
    habit_id: int
    day: date
    created: bool


class CheckinListOut(BaseModel):
    habit_id: int
    days: list[date]


class DailyCountOut(BaseModel):
    date: date
    count: int
    rate: float


class OverviewOut(BaseModel):
    today: date
    days: int
    total_habits: int
    active_habits: int
    archived_habits: int
    checked_in_today: int
    checkins_in_range: int
    best_current_streak: int
    daily: list[DailyCountOut]


class HealthOut(BaseModel):
    status: str
    version: str
