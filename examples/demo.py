"""End-to-end demo: build a one-week roster, book appointments, report.

Run from the repository root:

    PYTHONPATH=src python3 examples/demo.py
"""

from datetime import date, datetime, time

from appointment_scheduler_lite import (
    Appointment,
    Employee,
    ShiftTemplate,
    detect_appointment_conflicts,
    fairness_report,
    find_available_slots,
    generate_schedule,
    hours_per_employee,
    schedule_to_markdown,
    validate_schedule,
)


def main() -> None:
    employees = [
        Employee(id="e1", name="Alice", skills=frozenset({"barista"})),
        Employee(id="e2", name="Ben"),
        Employee(id="e3", name="Cara"),
    ]
    templates = [
        ShiftTemplate(name="Morning", start_time=time(9, 0), end_time=time(17, 0)),
        ShiftTemplate(name="Evening", start_time=time(13, 0), end_time=time(21, 0)),
    ]
    start = date(2026, 1, 5)

    result = generate_schedule(employees, templates, start, 7)
    print("=== Weekly roster (2026-01-05 to 2026-01-11) ===")
    print(schedule_to_markdown(result.assignments, employees, start, 7), end="")
    print(f"Assignments: {len(result.assignments)}")
    print(f"Unfilled slots: {len(result.unfilled)}")
    print(f"Rule violations: {len(validate_schedule(result.assignments, employees))}")

    print()
    print("=== Hours per employee ===")
    names = {employee.id: employee.name for employee in employees}
    for employee_id, hours in hours_per_employee(result.assignments).items():
        print(f"{names[employee_id]}: {hours:.1f}h")
    report = fairness_report(result.assignments, employees)
    print(
        "Fairness: min={min:.1f}h max={max:.1f}h mean={mean:.1f}h range={range:.1f}h".format(
            **report
        )
    )

    appointments = [
        Appointment(
            id="a1",
            resource_id="room-1",
            customer_name="Kim",
            start=datetime(2026, 1, 5, 10, 0),
            end=datetime(2026, 1, 5, 11, 0),
            service="Consult",
        ),
        Appointment(
            id="a2",
            resource_id="room-1",
            customer_name="Lee",
            start=datetime(2026, 1, 5, 10, 30),
            end=datetime(2026, 1, 5, 11, 30),
            service="Consult",
        ),
        Appointment(
            id="a3",
            resource_id="room-1",
            customer_name="Park",
            start=datetime(2026, 1, 5, 13, 0),
            end=datetime(2026, 1, 5, 14, 0),
            service="Follow-up",
        ),
    ]

    print()
    print("=== Appointment conflicts on 2026-01-05 ===")
    conflicts = detect_appointment_conflicts(appointments)
    if conflicts:
        for conflict in conflicts:
            print(
                f"{conflict.first_id} overlaps {conflict.second_id} on "
                f"{conflict.group_key} for {conflict.overlap_minutes:.0f} minutes"
            )
    else:
        print("No conflicts")

    print()
    print("=== Available 60-minute slots for room-1 on 2026-01-05 ===")
    slots = find_available_slots("room-1", start, appointments, slot_minutes=60)
    for slot in slots:
        print(f"{slot.start.strftime('%H:%M')}-{slot.end.strftime('%H:%M')}")


if __name__ == "__main__":
    main()
