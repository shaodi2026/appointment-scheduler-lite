import unittest
from datetime import date, datetime, time

from appointment_scheduler_lite.models import (
    Appointment,
    Employee,
    SchedulingRules,
    ShiftTemplate,
)


class ModelTests(unittest.TestCase):
    def test_employee_defaults(self):
        employee = Employee(id="e1", name="Alice")
        self.assertEqual(employee.max_hours_per_day, 8.0)
        self.assertEqual(employee.max_consecutive_days, 5)
        self.assertEqual(employee.skills, frozenset())

    def test_employee_rejects_empty_id(self):
        with self.assertRaises(ValueError):
            Employee(id="", name="Alice")

    def test_employee_rejects_bad_caps(self):
        with self.assertRaises(ValueError):
            Employee(id="e1", name="Alice", max_hours_per_day=0)
        with self.assertRaises(ValueError):
            Employee(id="e1", name="Alice", max_consecutive_days=0)

    def test_shift_duration_same_day(self):
        template = ShiftTemplate(name="Morning", start_time=time(9, 0), end_time=time(17, 0))
        self.assertEqual(template.duration_hours, 8.0)

    def test_shift_duration_overnight(self):
        template = ShiftTemplate(name="Night", start_time=time(22, 0), end_time=time(6, 0))
        self.assertEqual(template.duration_hours, 8.0)
        start, end = template.interval_for(date(2026, 1, 5))
        self.assertEqual(start, datetime(2026, 1, 5, 22, 0))
        self.assertEqual(end, datetime(2026, 1, 6, 6, 0))

    def test_shift_rejects_zero_length(self):
        with self.assertRaises(ValueError):
            ShiftTemplate(name="Bad", start_time=time(9, 0), end_time=time(9, 0))

    def test_appointment_duration_and_validation(self):
        appointment = Appointment(
            id="a1",
            resource_id="room-1",
            customer_name="Kim",
            start=datetime(2026, 1, 5, 10, 0),
            end=datetime(2026, 1, 5, 11, 30),
        )
        self.assertEqual(appointment.duration_minutes, 90.0)
        self.assertEqual(appointment.duration_hours, 1.5)
        with self.assertRaises(ValueError):
            Appointment(
                id="a2",
                resource_id="room-1",
                customer_name="Kim",
                start=datetime(2026, 1, 5, 11, 0),
                end=datetime(2026, 1, 5, 10, 0),
            )

    def test_rules_validation(self):
        rules = SchedulingRules()
        self.assertEqual(rules.min_rest_hours, 11.0)
        with self.assertRaises(ValueError):
            SchedulingRules(min_rest_hours=-1)


if __name__ == "__main__":
    unittest.main()
