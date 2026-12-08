"""CSV and Markdown export for rosters and appointments."""

from __future__ import annotations

import csv
import io
from collections import defaultdict
from datetime import date, timedelta

from .models import Appointment, Employee, ShiftAssignment


def _name_map(employees: list[Employee] | None) -> dict[str, str]:
    if not employees:
        return {}
    return {employee.id: employee.name for employee in employees}


def schedule_to_csv(
    assignments: list[ShiftAssignment], employees: list[Employee] | None = None
) -> str:
    """Render assignments as CSV with one row per assignment."""
    names = _name_map(employees)
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        ["date", "employee_id", "employee_name", "shift", "start", "end", "hours"]
    )
    ordered = sorted(assignments, key=lambda item: (item.start, item.employee_id))
    for assignment in ordered:
        writer.writerow(
            [
                assignment.day.isoformat(),
                assignment.employee_id,
                names.get(assignment.employee_id, assignment.employee_id),
                assignment.template_name,
                assignment.start.strftime("%H:%M"),
                assignment.end.strftime("%H:%M"),
                f"{assignment.duration_hours:.2f}",
            ]
        )
    return buffer.getvalue()


def schedule_to_markdown(
    assignments: list[ShiftAssignment],
    employees: list[Employee],
    start_date: date,
    num_days: int,
) -> str:
    """Render a pivot table: one row per employee, one column per day."""
    if num_days < 1:
        raise ValueError("num_days must be at least 1")
    days = [start_date + timedelta(days=offset) for offset in range(num_days)]
    cells: dict[tuple[str, date], list[str]] = defaultdict(list)
    for assignment in assignments:
        cells[(assignment.employee_id, assignment.day)].append(assignment.template_name)
    header = "| Employee | " + " | ".join(day.strftime("%m-%d") for day in days) + " |"
    separator = "| --- | " + " | ".join("---" for _day in days) + " |"
    lines = [header, separator]
    for employee in sorted(employees, key=lambda item: item.id):
        row_cells = []
        for day in days:
            names = cells.get((employee.id, day), [])
            row_cells.append("+".join(sorted(names)) if names else "-")
        lines.append(f"| {employee.name} | " + " | ".join(row_cells) + " |")
    return "\n".join(lines) + "\n"


def appointments_to_csv(appointments: list[Appointment]) -> str:
    """Render appointments as CSV with one row per booking."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        ["id", "resource_id", "customer", "service", "start", "end", "hours", "employee_id"]
    )
    ordered = sorted(appointments, key=lambda item: (item.start, item.id))
    for appointment in ordered:
        writer.writerow(
            [
                appointment.id,
                appointment.resource_id,
                appointment.customer_name,
                appointment.service,
                appointment.start.isoformat(timespec="minutes"),
                appointment.end.isoformat(timespec="minutes"),
                f"{appointment.duration_hours:.2f}",
                appointment.employee_id or "",
            ]
        )
    return buffer.getvalue()


def appointments_to_markdown(appointments: list[Appointment]) -> str:
    """Render appointments as a Markdown table sorted by start time."""
    lines = [
        "| ID | Resource | Customer | Service | Start | End | Hours |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    ordered = sorted(appointments, key=lambda item: (item.start, item.id))
    for appointment in ordered:
        lines.append(
            "| {id} | {resource} | {customer} | {service} | {start} | {end} | {hours:.2f} |".format(
                id=appointment.id,
                resource=appointment.resource_id,
                customer=appointment.customer_name,
                service=appointment.service or "-",
                start=appointment.start.strftime("%Y-%m-%d %H:%M"),
                end=appointment.end.strftime("%H:%M"),
                hours=appointment.duration_hours,
            )
        )
    return "\n".join(lines) + "\n"
