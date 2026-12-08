import unittest
from datetime import date, datetime, time

from appointment_scheduler_lite.export import (
    appointments_to_csv,
    appointments_to_markdown,
    schedule_to_csv,
    schedule_to_markdown,
)
from appointment_scheduler_lite.models import Appointment, Employee, ShiftTemplate
from appointment_scheduler_lite.scheduler import generate_schedule
from appointment_scheduler_lite.stats import (
    appointment_stats,
    fairness_report,
    hours_per_day,
    resource_utilization,
    roster_utilization,
)

START = date(2026, 1, 5)


class ExportStatsTests(unittest.TestCase):
    def setUp(self):
        self.employees = [
            Employee(id="e1", name="Alice"),
            Employee(id="e2", name="Ben"),
        ]
        templates = [ShiftTemplate(name="Morning", start_time=time(9, 0), end_time=time(17, 0))]
        self.result = generate_schedule(self.employees, templates, START, 4)

    def test_schedule_csv_header_and_rows(self):
        text = schedule_to_csv(self.result.assignments, self.employees)
        lines = text.strip().splitlines()
        self.assertEqual(
            lines[0], "date,employee_id,employee_name,shift,start,end,hours"
        )
        self.assertEqual(len(lines), 1 + len(self.result.assignments))
        self.assertIn("Morning", lines[1])
        self.assertIn("8.00", lines[1])

    def test_schedule_markdown_pivot(self):
        text = schedule_to_markdown(self.result.assignments, self.employees, START, 4)
        self.assertIn("| Employee | 01-05 | 01-06 | 01-07 | 01-08 |", text)
        self.assertIn("| Alice |", text)
        self.assertIn("Morning", text)

    def test_appointment_exports(self):
        appointments = [
            Appointment(
                id="a1",
                resource_id="room-1",
                customer_name="Kim",
                start=datetime(2026, 1, 5, 10, 0),
                end=datetime(2026, 1, 5, 11, 0),
                service="Consult",
            )
        ]
        csv_text = appointments_to_csv(appointments)
        self.assertIn("a1,room-1,Kim,Consult", csv_text)
        markdown = appointments_to_markdown(appointments)
        self.assertIn("| a1 | room-1 | Kim | Consult | 2026-01-05 10:00 | 11:00 | 1.00 |", markdown)

    def test_fairness_and_utilization(self):
        report = fairness_report(self.result.assignments, self.employees)
        self.assertEqual(report["total"], 32.0)
        self.assertEqual(report["range"], 0.0)
        utilization = roster_utilization(self.result.assignments, self.employees, 4)
        self.assertEqual(utilization, 0.5)
        per_day = hours_per_day(self.result.assignments)
        self.assertEqual(per_day[START], 8.0)

    def test_appointment_stats_and_resource_utilization(self):
        appointments = [
            Appointment(
                id="a1",
                resource_id="room-1",
                customer_name="Kim",
                start=datetime(2026, 1, 5, 9, 0),
                end=datetime(2026, 1, 5, 12, 0),
            ),
            Appointment(
                id="a2",
                resource_id="room-1",
                customer_name="Lee",
                start=datetime(2026, 1, 5, 11, 0),
                end=datetime(2026, 1, 5, 13, 0),
            ),
        ]
        stats = appointment_stats(appointments)
        self.assertEqual(stats["room-1"]["count"], 2.0)
        self.assertEqual(stats["room-1"]["booked_hours"], 5.0)
        # Overlap 11:00-12:00 counted once: booked 09:00-13:00 of 09:00-17:00.
        utilization = resource_utilization(
            appointments,
            "room-1",
            datetime(2026, 1, 5, 9, 0),
            datetime(2026, 1, 5, 17, 0),
        )
        self.assertEqual(utilization, 0.5)


if __name__ == "__main__":
    unittest.main()
