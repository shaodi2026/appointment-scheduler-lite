"""Overlap and conflict detection using a sweep over sorted intervals."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime

from .models import Appointment, Conflict, ShiftAssignment


def overlaps(
    a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime
) -> bool:
    """Return True when two half-open intervals share any instant.

    Intervals that only touch at an endpoint do not overlap, so a shift
    ending at 17:00 and another starting at 17:00 are compatible.
    """
    return a_start < b_end and b_start < a_end


def _sweep_conflicts(items: list[tuple[str, datetime, datetime]], group_key: str) -> list[Conflict]:
    """Find all overlapping pairs in one group with a sweep line.

    Items are sorted by start. An active list keeps intervals that have
    not ended yet; every active interval overlaps the current one because
    its start is at or before the current start and its end is after it.
    """
    ordered = sorted(items, key=lambda item: (item[1], item[2], item[0]))
    active: list[tuple[str, datetime, datetime]] = []
    found: list[Conflict] = []
    for item_id, start, end in ordered:
        active = [entry for entry in active if entry[2] > start]
        for other_id, other_start, other_end in active:
            overlap_start = max(start, other_start)
            overlap_end = min(end, other_end)
            first_id, second_id = sorted((other_id, item_id))
            found.append(
                Conflict(
                    first_id=first_id,
                    second_id=second_id,
                    group_key=group_key,
                    overlap_start=overlap_start,
                    overlap_end=overlap_end,
                )
            )
        active.append((item_id, start, end))
    found.sort(key=lambda c: (c.group_key, c.first_id, c.second_id, c.overlap_start))
    return found


def detect_appointment_conflicts(
    appointments: list[Appointment], group_by: str = "resource_id"
) -> list[Conflict]:
    """Detect overlapping appointments grouped by resource or employee.

    ``group_by`` accepts ``"resource_id"`` (default) or ``"employee_id"``.
    Appointments without an employee are skipped for employee grouping.
    """
    if group_by not in ("resource_id", "employee_id"):
        raise ValueError("group_by must be 'resource_id' or 'employee_id'")
    groups: dict[str, list[tuple[str, datetime, datetime]]] = defaultdict(list)
    for appointment in appointments:
        key = appointment.resource_id if group_by == "resource_id" else appointment.employee_id
        if key is None:
            continue
        groups[key].append((appointment.id, appointment.start, appointment.end))
    conflicts: list[Conflict] = []
    for key in sorted(groups):
        conflicts.extend(_sweep_conflicts(groups[key], key))
    conflicts.sort(key=lambda c: (c.group_key, c.first_id, c.second_id))
    return conflicts


def detect_shift_conflicts(assignments: list[ShiftAssignment]) -> list[Conflict]:
    """Detect overlapping shifts for the same employee."""
    groups: dict[str, list[tuple[str, datetime, datetime]]] = defaultdict(list)
    for index, assignment in enumerate(assignments):
        label = f"{assignment.template_name}@{assignment.day.isoformat()}#{index}"
        groups[assignment.employee_id].append((label, assignment.start, assignment.end))
    conflicts: list[Conflict] = []
    for key in sorted(groups):
        conflicts.extend(_sweep_conflicts(groups[key], key))
    conflicts.sort(key=lambda c: (c.group_key, c.first_id, c.second_id))
    return conflicts


def has_conflict(candidate: Appointment, existing: list[Appointment]) -> bool:
    """Return True when a candidate appointment overlaps a same-resource booking."""
    for other in existing:
        if other.id == candidate.id:
            continue
        if other.resource_id != candidate.resource_id:
            continue
        if overlaps(candidate.start, candidate.end, other.start, other.end):
            return True
    return False


def conflicting_appointments(
    candidate: Appointment, existing: list[Appointment]
) -> list[Appointment]:
    """Return every existing appointment that blocks the candidate."""
    result = [
        other
        for other in existing
        if other.id != candidate.id
        and other.resource_id == candidate.resource_id
        and overlaps(candidate.start, candidate.end, other.start, other.end)
    ]
    result.sort(key=lambda item: (item.start, item.id))
    return result
