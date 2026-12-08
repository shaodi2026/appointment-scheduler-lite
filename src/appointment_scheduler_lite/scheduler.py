"""Greedy roster generation honouring rest, hours, and skill rules."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from .conflicts import overlaps
from .models import (
    Employee,
    ScheduleResult,
    SchedulingRules,
    ShiftAssignment,
    ShiftTemplate,
    UnfilledSlot,
    Violation,
)


def _consecutive_streak_if_assigned(assigned_days: set[date], day: date) -> int:
    """Count the run of consecutive worked days ending on ``day``."""
    streak = 1
    cursor = day - timedelta(days=1)
    while cursor in assigned_days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def generate_schedule(
    employees: list[Employee],
    templates: list[ShiftTemplate],
    start_date: date,
    num_days: int,
    rules: SchedulingRules | None = None,
) -> ScheduleResult:
    """Generate a roster for ``num_days`` starting at ``start_date``.

    Employees are considered in order of fewest accumulated hours so the
    load spreads evenly. A candidate is skipped when a skill is missing,
    the day is marked unavailable, daily hours would be exceeded, the
    consecutive-days cap would be exceeded, the rest gap since the last
    shift is too short, or the shift would overlap an existing assignment.
    Slots that nobody can take are reported as unfilled rather than
    silently dropped.
    """
    if num_days < 1:
        raise ValueError("num_days must be at least 1")
    if not employees:
        raise ValueError("at least one employee is required")
    if not templates:
        raise ValueError("at least one shift template is required")
    active_rules = rules or SchedulingRules()

    assignments: list[ShiftAssignment] = []
    unfilled: list[UnfilledSlot] = []
    total_hours: dict[str, float] = {employee.id: 0.0 for employee in employees}
    hours_by_day: dict[tuple[str, date], float] = defaultdict(float)
    assigned_days: dict[str, set[date]] = {employee.id: set() for employee in employees}
    assignments_by_employee: dict[str, list[ShiftAssignment]] = defaultdict(list)

    for offset in range(num_days):
        day = start_date + timedelta(days=offset)
        for template in templates:
            shift_start, shift_end = template.interval_for(day)
            missing = 0
            for _slot in range(template.required_headcount):
                candidates = sorted(
                    employees, key=lambda emp: (total_hours[emp.id], emp.id)
                )
                chosen: Employee | None = None
                for employee in candidates:
                    if template.required_skill and template.required_skill not in employee.skills:
                        continue
                    if day in employee.unavailable_dates:
                        continue
                    daily_cap = min(employee.max_hours_per_day, active_rules.max_hours_per_day)
                    if hours_by_day[(employee.id, day)] + template.duration_hours > daily_cap + 1e-9:
                        continue
                    consecutive_cap = min(
                        employee.max_consecutive_days, active_rules.max_consecutive_days
                    )
                    streak = _consecutive_streak_if_assigned(assigned_days[employee.id], day)
                    if day not in assigned_days[employee.id] and streak > consecutive_cap:
                        continue
                    own = assignments_by_employee[employee.id]
                    if any(
                        overlaps(shift_start, shift_end, other.start, other.end)
                        for other in own
                    ):
                        continue
                    if own:
                        last_end = max(other.end for other in own if other.end <= shift_start) if any(
                            other.end <= shift_start for other in own
                        ) else None
                        if last_end is not None:
                            rest_hours = (shift_start - last_end).total_seconds() / 3600.0
                            if rest_hours < active_rules.min_rest_hours - 1e-9:
                                continue
                    chosen = employee
                    break
                if chosen is None:
                    missing += 1
                    continue
                assignment = ShiftAssignment(
                    employee_id=chosen.id,
                    day=day,
                    template_name=template.name,
                    start=shift_start,
                    end=shift_end,
                )
                assignments.append(assignment)
                assignments_by_employee[chosen.id].append(assignment)
                total_hours[chosen.id] += template.duration_hours
                hours_by_day[(chosen.id, day)] += template.duration_hours
                assigned_days[chosen.id].add(day)
            if missing:
                unfilled.append(
                    UnfilledSlot(
                        day=day,
                        template_name=template.name,
                        missing_headcount=missing,
                        reason="no eligible employee under current rules",
                    )
                )

    assignments.sort(key=lambda item: (item.start, item.template_name, item.employee_id))
    return ScheduleResult(assignments=assignments, unfilled=unfilled)


def validate_schedule(
    assignments: list[ShiftAssignment],
    employees: list[Employee],
    rules: SchedulingRules | None = None,
) -> list[Violation]:
    """Check a roster against every rule and return all violations found."""
    active_rules = rules or SchedulingRules()
    by_id = {employee.id: employee for employee in employees}
    violations: list[Violation] = []

    grouped: dict[str, list[ShiftAssignment]] = defaultdict(list)
    for assignment in assignments:
        grouped[assignment.employee_id].append(assignment)
        if assignment.employee_id not in by_id:
            violations.append(
                Violation(
                    employee_id=assignment.employee_id,
                    kind="unknown_employee",
                    detail=f"assignment on {assignment.day} references an unknown employee",
                )
            )

    for employee_id, own in grouped.items():
        employee = by_id.get(employee_id)
        if employee is None:
            continue
        ordered = sorted(own, key=lambda item: item.start)
        for index, assignment in enumerate(ordered):
            for other in ordered[index + 1 :]:
                if overlaps(assignment.start, assignment.end, other.start, other.end):
                    violations.append(
                        Violation(
                            employee_id=employee_id,
                            kind="overlap",
                            detail=(
                                f"{assignment.template_name} on {assignment.day} overlaps "
                                f"{other.template_name} on {other.day}"
                            ),
                        )
                    )
        daily: dict[date, float] = defaultdict(float)
        for assignment in ordered:
            daily[assignment.day] += assignment.duration_hours
            if assignment.day in employee.unavailable_dates:
                violations.append(
                    Violation(
                        employee_id=employee_id,
                        kind="unavailable_date",
                        detail=f"assigned on unavailable date {assignment.day}",
                    )
                )
        daily_cap = min(employee.max_hours_per_day, active_rules.max_hours_per_day)
        for day, hours in sorted(daily.items()):
            if hours > daily_cap + 1e-9:
                violations.append(
                    Violation(
                        employee_id=employee_id,
                        kind="daily_hours",
                        detail=f"{hours:.2f}h on {day} exceeds cap {daily_cap:.2f}h",
                    )
                )
        worked_days = sorted(daily)
        consecutive_cap = min(employee.max_consecutive_days, active_rules.max_consecutive_days)
        run = 1
        for previous, current in zip(worked_days, worked_days[1:]):
            if current == previous + timedelta(days=1):
                run += 1
                if run > consecutive_cap:
                    violations.append(
                        Violation(
                            employee_id=employee_id,
                            kind="consecutive_days",
                            detail=f"run of {run} days ending {current} exceeds cap {consecutive_cap}",
                        )
                    )
            else:
                run = 1
        for previous_assignment, next_assignment in zip(ordered, ordered[1:]):
            if next_assignment.start >= previous_assignment.end:
                rest_hours = (
                    next_assignment.start - previous_assignment.end
                ).total_seconds() / 3600.0
                if rest_hours < active_rules.min_rest_hours - 1e-9:
                    violations.append(
                        Violation(
                            employee_id=employee_id,
                            kind="rest_gap",
                            detail=(
                                f"only {rest_hours:.2f}h rest before "
                                f"{next_assignment.template_name} on {next_assignment.day}"
                            ),
                        )
                    )
    violations.sort(key=lambda item: (item.employee_id, item.kind, item.detail))
    return violations
