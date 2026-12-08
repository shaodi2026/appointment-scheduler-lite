import unittest
from datetime import date, time

from appointment_scheduler_lite.models import Employee, SchedulingRules, ShiftTemplate
from appointment_scheduler_lite.scheduler import generate_schedule, validate_schedule
from appointment_scheduler_lite.stats import hours_per_employee

START = date(2026, 1, 5)  # Monday


def morning_evening():
    return [
        ShiftTemplate(name="Morning", start_time=time(9, 0), end_time=time(17, 0)),
        ShiftTemplate(name="Evening", start_time=time(13, 0), end_time=time(21, 0)),
    ]


class SchedulerTests(unittest.TestCase):
    def test_generates_full_week_without_violations(self):
        employees = [
            Employee(id="e1", name="Alice"),
            Employee(id="e2", name="Ben"),
            Employee(id="e3", name="Cara"),
        ]
        result = generate_schedule(employees, morning_evening(), START, 7)
        self.assertTrue(result.is_fully_staffed, result.unfilled)
        self.assertEqual(len(result.assignments), 14)
        self.assertEqual(validate_schedule(result.assignments, employees), [])

    def test_load_is_spread_across_employees(self):
        employees = [Employee(id=f"e{i}", name=f"Staff {i}") for i in range(1, 4)]
        result = generate_schedule(employees, morning_evening(), START, 7)
        totals = hours_per_employee(result.assignments)
        self.assertEqual(set(totals), {"e1", "e2", "e3"})
        self.assertLessEqual(max(totals.values()) - min(totals.values()), 16.0)

    def test_consecutive_days_cap_creates_unfilled(self):
        employees = [Employee(id="e1", name="Alice", max_consecutive_days=2)]
        templates = [ShiftTemplate(name="Morning", start_time=time(9, 0), end_time=time(17, 0))]
        result = generate_schedule(employees, templates, START, 4)
        # Days 1-2 fill, day 3 is blocked by the cap, and the forced rest
        # day breaks the streak so day 4 can be assigned again.
        self.assertEqual(len(result.assignments), 3)
        self.assertEqual(len(result.unfilled), 1)
        self.assertEqual(result.unfilled[0].day, date(2026, 1, 7))
        self.assertEqual(validate_schedule(result.assignments, employees), [])

    def test_daily_hours_cap_blocks_second_shift(self):
        employees = [Employee(id="e1", name="Alice", max_hours_per_day=8)]
        templates = [
            ShiftTemplate(name="Morning", start_time=time(9, 0), end_time=time(13, 0)),
            ShiftTemplate(name="Afternoon", start_time=time(13, 0), end_time=time(17, 0)),
            ShiftTemplate(name="Evening", start_time=time(17, 0), end_time=time(21, 0)),
        ]
        rules = SchedulingRules(min_rest_hours=0)
        result = generate_schedule(employees, templates, START, 1, rules)
        self.assertEqual(len(result.assignments), 2)
        self.assertEqual(len(result.unfilled), 1)

    def test_skill_requirement_filters_candidates(self):
        employees = [
            Employee(id="e1", name="Alice", skills=frozenset({"barista"})),
            Employee(id="e2", name="Ben"),
        ]
        templates = [
            ShiftTemplate(
                name="Bar",
                start_time=time(9, 0),
                end_time=time(17, 0),
                required_skill="barista",
            )
        ]
        result = generate_schedule(employees, templates, START, 3)
        self.assertTrue(all(item.employee_id == "e1" for item in result.assignments))

    def test_unavailable_date_is_respected(self):
        employees = [
            Employee(id="e1", name="Alice", unavailable_dates=frozenset({START})),
            Employee(id="e2", name="Ben"),
        ]
        templates = [ShiftTemplate(name="Morning", start_time=time(9, 0), end_time=time(17, 0))]
        result = generate_schedule(employees, templates, START, 1)
        self.assertEqual(result.assignments[0].employee_id, "e2")

    def test_rest_gap_blocks_early_shift_after_late_shift(self):
        employees = [Employee(id="e1", name="Alice")]
        templates = [
            ShiftTemplate(name="Late", start_time=time(14, 0), end_time=time(23, 0)),
            ShiftTemplate(name="Early", start_time=time(6, 0), end_time=time(10, 0)),
        ]
        # Day 1: Late filled first by template order in a one-template run is
        # not the scenario here; instead validate the validator catches a
        # short rest gap on a hand-built roster.
        from datetime import datetime

        from appointment_scheduler_lite.models import ShiftAssignment

        assignments = [
            ShiftAssignment("e1", START, "Late", datetime(2026, 1, 5, 14, 0), datetime(2026, 1, 5, 23, 0)),
            ShiftAssignment(
                "e1",
                date(2026, 1, 6),
                "Early",
                datetime(2026, 1, 6, 6, 0),
                datetime(2026, 1, 6, 10, 0),
            ),
        ]
        violations = validate_schedule(assignments, employees)
        self.assertTrue(any(v.kind == "rest_gap" for v in violations))

    def test_validate_catches_overlap_and_daily_hours(self):
        from datetime import datetime

        from appointment_scheduler_lite.models import ShiftAssignment

        employees = [Employee(id="e1", name="Alice", max_hours_per_day=8)]
        assignments = [
            ShiftAssignment("e1", START, "A", datetime(2026, 1, 5, 9, 0), datetime(2026, 1, 5, 15, 0)),
            ShiftAssignment("e1", START, "B", datetime(2026, 1, 5, 14, 0), datetime(2026, 1, 5, 20, 0)),
        ]
        kinds = {v.kind for v in validate_schedule(assignments, employees)}
        self.assertIn("overlap", kinds)
        self.assertIn("daily_hours", kinds)

    def test_invalid_inputs_raise(self):
        employees = [Employee(id="e1", name="Alice")]
        with self.assertRaises(ValueError):
            generate_schedule([], morning_evening(), START, 7)
        with self.assertRaises(ValueError):
            generate_schedule(employees, morning_evening(), START, 0)


if __name__ == "__main__":
    unittest.main()
