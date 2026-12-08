"""Workload, fairness, and utilisation statistics."""

from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import date, datetime

from .models import Appointment, Employee, ShiftAssignment


def hours_per_employee(assignments: list[ShiftAssignment]) -> dict[str, float]:
    """Total assigned hours keyed by employee id."""
    totals: dict[str, float] = defaultdict(float)
    for assignment in assignments:
        totals[assignment.employee_id] += assignment.duration_hours
    return dict(sorted(totals.items()))


def shift_count_per_employee(assignments: list[ShiftAssignment]) -> dict[str, int]:
    """Number of shifts keyed by employee id."""
    counts: dict[str, int] = defaultdict(int)
    for assignment in assignments:
        counts[assignment.employee_id] += 1
    return dict(sorted(counts.items()))


def hours_per_day(assignments: list[ShiftAssignment]) -> dict[date, float]:
    """Total assigned hours keyed by calendar day."""
    totals: dict[date, float] = defaultdict(float)
    for assignment in assignments:
        totals[assignment.day] += assignment.duration_hours
    return dict(sorted(totals.items()))


def fairness_report(
    assignments: list[ShiftAssignment], employees: list[Employee] | None = None
) -> dict[str, float]:
    """Summarise how evenly hours are spread across employees.

    Employees with no assignments count as zero hours when an employee
    list is supplied, which keeps the report honest for idle staff.
    """
    totals = hours_per_employee(assignments)
    if employees:
        values = [totals.get(employee.id, 0.0) for employee in employees]
    else:
        values = list(totals.values())
    if not values:
        return {"min": 0.0, "max": 0.0, "mean": 0.0, "stdev": 0.0, "range": 0.0, "total": 0.0}
    mean = statistics.fmean(values)
    stdev = statistics.pstdev(values) if len(values) > 1 else 0.0
    return {
        "min": round(min(values), 4),
        "max": round(max(values), 4),
        "mean": round(mean, 4),
        "stdev": round(stdev, 4),
        "range": round(max(values) - min(values), 4),
        "total": round(sum(values), 4),
    }


def roster_utilization(
    assignments: list[ShiftAssignment],
    employees: list[Employee],
    num_days: int,
    max_hours_per_day: float = 8.0,
) -> float:
    """Assigned hours as a fraction of theoretical maximum capacity."""
    if num_days < 1:
        raise ValueError("num_days must be at least 1")
    if not employees:
        raise ValueError("at least one employee is required")
    capacity = len(employees) * num_days * max_hours_per_day
    assigned = sum(assignment.duration_hours for assignment in assignments)
    return round(assigned / capacity, 4)


def appointment_stats(appointments: list[Appointment]) -> dict[str, dict[str, float]]:
    """Per-resource booking count and booked hours."""
    grouped: dict[str, dict[str, float]] = {}
    counts: dict[str, int] = defaultdict(int)
    hours: dict[str, float] = defaultdict(float)
    for appointment in appointments:
        counts[appointment.resource_id] += 1
        hours[appointment.resource_id] += appointment.duration_hours
    for resource_id in sorted(counts):
        grouped[resource_id] = {
            "count": float(counts[resource_id]),
            "booked_hours": round(hours[resource_id], 4),
        }
    return grouped


def resource_utilization(
    appointments: list[Appointment],
    resource_id: str,
    window_start: datetime,
    window_end: datetime,
) -> float:
    """Booked fraction of a resource inside a time window.

    Overlapping bookings are merged before measuring so double-booked
    time is never counted twice.
    """
    if window_end <= window_start:
        raise ValueError("window end must be after window start")
    from .availability import merge_intervals

    clipped = [
        (max(item.start, window_start), min(item.end, window_end))
        for item in appointments
        if item.resource_id == resource_id and item.start < window_end and window_start < item.end
    ]
    merged = merge_intervals(clipped)
    booked_seconds = sum((end - start).total_seconds() for start, end in merged)
    window_seconds = (window_end - window_start).total_seconds()
    return round(booked_seconds / window_seconds, 4)
