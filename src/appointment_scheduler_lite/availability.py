"""Free-interval computation and bookable slot search."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from .conflicts import overlaps
from .models import Appointment, Employee, ShiftAssignment, TimeSlot


def merge_intervals(
    intervals: list[tuple[datetime, datetime]],
) -> list[tuple[datetime, datetime]]:
    """Merge overlapping or touching intervals into a minimal sorted list."""
    valid = [(start, end) for start, end in intervals if end > start]
    if not valid:
        return []
    ordered = sorted(valid)
    merged: list[tuple[datetime, datetime]] = [ordered[0]]
    for start, end in ordered[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))
    return merged


def compute_free_intervals(
    busy: list[tuple[datetime, datetime]],
    window_start: datetime,
    window_end: datetime,
) -> list[tuple[datetime, datetime]]:
    """Return the parts of a window not covered by any busy interval."""
    if window_end <= window_start:
        raise ValueError("window end must be after window start")
    clipped = [
        (max(start, window_start), min(end, window_end))
        for start, end in busy
        if overlaps(start, end, window_start, window_end)
    ]
    merged = merge_intervals(clipped)
    free: list[tuple[datetime, datetime]] = []
    cursor = window_start
    for start, end in merged:
        if start > cursor:
            free.append((cursor, start))
        cursor = max(cursor, end)
    if cursor < window_end:
        free.append((cursor, window_end))
    return free


def find_available_slots(
    resource_id: str,
    day: date,
    appointments: list[Appointment],
    working_start: time = time(9, 0),
    working_end: time = time(18, 0),
    slot_minutes: int = 60,
    buffer_minutes: int = 0,
) -> list[TimeSlot]:
    """List bookable slots of ``slot_minutes`` inside one working day.

    Existing appointments on the resource block time, expanded by
    ``buffer_minutes`` on both sides. Slots are aligned to the start of
    each free interval and only whole slots are returned.
    """
    if slot_minutes < 1:
        raise ValueError("slot_minutes must be at least 1")
    if buffer_minutes < 0:
        raise ValueError("buffer_minutes must not be negative")
    window_start = datetime.combine(day, working_start)
    window_end = datetime.combine(day, working_end)
    if window_end <= window_start:
        raise ValueError("working end must be after working start")
    buffer = timedelta(minutes=buffer_minutes)
    busy = [
        (appointment.start - buffer, appointment.end + buffer)
        for appointment in appointments
        if appointment.resource_id == resource_id
    ]
    slots: list[TimeSlot] = []
    step = timedelta(minutes=slot_minutes)
    for free_start, free_end in compute_free_intervals(busy, window_start, window_end):
        cursor = free_start
        while cursor + step <= free_end:
            slots.append(TimeSlot(resource_id=resource_id, start=cursor, end=cursor + step))
            cursor += step
    return slots


def find_earliest_slot(
    resource_id: str,
    appointments: list[Appointment],
    duration_minutes: int,
    start_day: date,
    search_days: int = 14,
    working_start: time = time(9, 0),
    working_end: time = time(18, 0),
    buffer_minutes: int = 0,
) -> TimeSlot | None:
    """Return the first slot that fits ``duration_minutes``, or None."""
    if search_days < 1:
        raise ValueError("search_days must be at least 1")
    for offset in range(search_days):
        day = start_day + timedelta(days=offset)
        slots = find_available_slots(
            resource_id=resource_id,
            day=day,
            appointments=appointments,
            working_start=working_start,
            working_end=working_end,
            slot_minutes=duration_minutes,
            buffer_minutes=buffer_minutes,
        )
        if slots:
            return slots[0]
    return None


def is_employee_available(
    employee: Employee,
    start: datetime,
    end: datetime,
    assignments: list[ShiftAssignment],
    appointments: list[Appointment],
) -> bool:
    """Return True when an employee is free and not marked unavailable."""
    if end <= start:
        raise ValueError("end must be after start")
    if start.date() in employee.unavailable_dates or end.date() in employee.unavailable_dates:
        return False
    for assignment in assignments:
        if assignment.employee_id == employee.id and overlaps(
            start, end, assignment.start, assignment.end
        ):
            return False
    for appointment in appointments:
        if appointment.employee_id == employee.id and overlaps(
            start, end, appointment.start, appointment.end
        ):
            return False
    return True
