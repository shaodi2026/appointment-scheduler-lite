"""Core data models for scheduling and appointments."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta


@dataclass(frozen=True)
class Employee:
    """A person who can be assigned to shifts."""

    id: str
    name: str
    max_hours_per_day: float = 8.0
    max_consecutive_days: int = 5
    skills: frozenset[str] = frozenset()
    unavailable_dates: frozenset[date] = frozenset()

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("employee id must not be empty")
        if not self.name:
            raise ValueError("employee name must not be empty")
        if self.max_hours_per_day <= 0:
            raise ValueError("max_hours_per_day must be positive")
        if self.max_consecutive_days < 1:
            raise ValueError("max_consecutive_days must be at least 1")


@dataclass(frozen=True)
class ShiftTemplate:
    """A recurring shift pattern, for example Morning 09:00-17:00."""

    name: str
    start_time: time
    end_time: time
    required_headcount: int = 1
    required_skill: str | None = None

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("shift template name must not be empty")
        if self.required_headcount < 1:
            raise ValueError("required_headcount must be at least 1")
        if self.start_time == self.end_time:
            raise ValueError("shift start and end times must differ")

    @property
    def duration_hours(self) -> float:
        start_minutes = self.start_time.hour * 60 + self.start_time.minute
        end_minutes = self.end_time.hour * 60 + self.end_time.minute
        if end_minutes <= start_minutes:
            end_minutes += 24 * 60
        return (end_minutes - start_minutes) / 60.0

    def interval_for(self, day: date) -> tuple[datetime, datetime]:
        start = datetime.combine(day, self.start_time)
        end = datetime.combine(day, self.end_time)
        if end <= start:
            end += timedelta(days=1)
        return start, end


@dataclass(frozen=True)
class ShiftAssignment:
    """One employee assigned to one shift on one day."""

    employee_id: str
    day: date
    template_name: str
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        if self.end <= self.start:
            raise ValueError("shift end must be after start")

    @property
    def duration_hours(self) -> float:
        return (self.end - self.start).total_seconds() / 3600.0


@dataclass(frozen=True)
class Appointment:
    """A booked appointment on a resource such as a room, chair, or employee."""

    id: str
    resource_id: str
    customer_name: str
    start: datetime
    end: datetime
    employee_id: str | None = None
    service: str = ""

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("appointment id must not be empty")
        if not self.resource_id:
            raise ValueError("resource_id must not be empty")
        if self.end <= self.start:
            raise ValueError("appointment end must be after start")

    @property
    def duration_hours(self) -> float:
        return (self.end - self.start).total_seconds() / 3600.0

    @property
    def duration_minutes(self) -> float:
        return (self.end - self.start).total_seconds() / 60.0


@dataclass(frozen=True)
class TimeSlot:
    """A free interval that can accept a booking."""

    resource_id: str
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        if self.end <= self.start:
            raise ValueError("slot end must be after start")

    @property
    def duration_minutes(self) -> float:
        return (self.end - self.start).total_seconds() / 60.0


@dataclass(frozen=True)
class SchedulingRules:
    """Global limits applied on top of per-employee limits."""

    max_consecutive_days: int = 5
    max_hours_per_day: float = 8.0
    min_rest_hours: float = 11.0

    def __post_init__(self) -> None:
        if self.max_consecutive_days < 1:
            raise ValueError("max_consecutive_days must be at least 1")
        if self.max_hours_per_day <= 0:
            raise ValueError("max_hours_per_day must be positive")
        if self.min_rest_hours < 0:
            raise ValueError("min_rest_hours must not be negative")


@dataclass(frozen=True)
class UnfilledSlot:
    """A required shift slot the scheduler could not fill."""

    day: date
    template_name: str
    missing_headcount: int
    reason: str


@dataclass
class ScheduleResult:
    """Output of schedule generation."""

    assignments: list[ShiftAssignment] = field(default_factory=list)
    unfilled: list[UnfilledSlot] = field(default_factory=list)

    @property
    def is_fully_staffed(self) -> bool:
        return not self.unfilled


@dataclass(frozen=True)
class Conflict:
    """An overlap between two appointments or two shifts."""

    first_id: str
    second_id: str
    group_key: str
    overlap_start: datetime
    overlap_end: datetime

    @property
    def overlap_minutes(self) -> float:
        return (self.overlap_end - self.overlap_start).total_seconds() / 60.0


@dataclass(frozen=True)
class Violation:
    """A scheduling rule violation found by validation."""

    employee_id: str
    kind: str
    detail: str
