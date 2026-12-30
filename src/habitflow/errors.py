"""Domain-level exceptions that the web layer maps to HTTP responses."""

from __future__ import annotations


class HabitFlowError(Exception):
    """Base class for expected, user-facing errors."""

    status_code = 400

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class NotFoundError(HabitFlowError):
    """The requested resource does not exist."""

    status_code = 404


class HabitNotFoundError(NotFoundError):
    def __init__(self, habit_id: int) -> None:
        super().__init__(f"Habit {habit_id} was not found.")
        self.habit_id = habit_id


class CheckinNotFoundError(NotFoundError):
    def __init__(self, habit_id: int, day: object) -> None:
        super().__init__(f"No check-in on {day} for habit {habit_id}.")


class ConflictError(HabitFlowError):
    """The request conflicts with the current state of the data."""

    status_code = 409


class HabitNameConflictError(ConflictError):
    def __init__(self, name: str) -> None:
        super().__init__(f"An active habit named {name!r} already exists.")
        self.name = name


class HabitArchivedError(ConflictError):
    def __init__(self, habit_id: int) -> None:
        super().__init__(
            "Archived habits are read-only. Restore the habit before changing its check-ins."
        )
        self.habit_id = habit_id


class InvalidCheckinError(HabitFlowError):
    """A check-in was requested for a day that is not allowed."""

    status_code = 422


class InvalidDateRangeError(HabitFlowError):
    """A query used a start date that comes after its end date."""

    status_code = 422
