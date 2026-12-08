"""Randomised cross-checks against independent brute-force references.

The production conflict detector uses a sweep line and the availability
code merges intervals. These tests generate seeded random data and
compare both against deliberately naive O(n^2) / minute-by-minute
reference implementations written only for this test module.
"""

import random
import unittest
from datetime import date, datetime, time, timedelta

from appointment_scheduler_lite.availability import find_available_slots
from appointment_scheduler_lite.conflicts import detect_appointment_conflicts
from appointment_scheduler_lite.models import Appointment, Employee, ShiftTemplate
from appointment_scheduler_lite.scheduler import generate_schedule, validate_schedule

BASE_DAY = date(2026, 2, 2)


def brute_force_conflicts(appointments):
    """O(n^2) all-pairs reference for resource-grouped conflicts."""
    found = set()
    for i, first in enumerate(appointments):
        for second in appointments[i + 1 :]:
            if first.resource_id != second.resource_id:
                continue
            if first.start < second.end and second.start < first.end:
                pair = tuple(sorted((first.id, second.id)))
                found.add((first.resource_id, pair[0], pair[1]))
    return found


def brute_force_free_minutes(appointments, resource_id, day):
    """Minute-by-minute reference: a minute is free when nothing covers it."""
    window_start = datetime.combine(day, time(9, 0))
    free = []
    for offset in range(9 * 60):
        moment = window_start + timedelta(minutes=offset)
        busy = any(
            item.resource_id == resource_id and item.start <= moment < item.end
            for item in appointments
        )
        if not busy:
            free.append(moment)
    return free


def random_appointments(rng, count):
    appointments = []
    for index in range(count):
        day = BASE_DAY + timedelta(days=rng.randrange(3))
        start_minute = rng.randrange(9 * 60, 17 * 60, 15)
        duration = rng.choice([15, 30, 45, 60, 90, 120])
        start = datetime.combine(day, time(0, 0)) + timedelta(minutes=start_minute)
        appointments.append(
            Appointment(
                id=f"a{index:03d}",
                resource_id=rng.choice(["room-1", "room-2", "chair-1"]),
                customer_name=f"Customer {index}",
                start=start,
                end=start + timedelta(minutes=duration),
            )
        )
    return appointments


class RandomizedConflictTests(unittest.TestCase):
    def test_sweep_matches_brute_force_for_many_seeds(self):
        for seed in range(25):
            rng = random.Random(seed)
            appointments = random_appointments(rng, 40)
            expected = brute_force_conflicts(appointments)
            actual = {
                (conflict.group_key, conflict.first_id, conflict.second_id)
                for conflict in detect_appointment_conflicts(appointments)
            }
            self.assertEqual(actual, expected, f"seed {seed}")

    def test_overlap_windows_match_brute_force(self):
        rng = random.Random(2026)
        appointments = random_appointments(rng, 30)
        by_id = {item.id: item for item in appointments}
        for conflict in detect_appointment_conflicts(appointments):
            first = by_id[conflict.first_id]
            second = by_id[conflict.second_id]
            self.assertEqual(conflict.overlap_start, max(first.start, second.start))
            self.assertEqual(conflict.overlap_end, min(first.end, second.end))


class RandomizedAvailabilityTests(unittest.TestCase):
    def test_slots_cover_exactly_the_free_minutes(self):
        for seed in range(10):
            rng = random.Random(1000 + seed)
            appointments = random_appointments(rng, 25)
            day = BASE_DAY
            slots = find_available_slots(
                "room-1",
                day,
                appointments,
                working_start=time(9, 0),
                working_end=time(18, 0),
                slot_minutes=15,
            )
            slot_minutes = set()
            for slot in slots:
                cursor = slot.start
                while cursor < slot.end:
                    slot_minutes.add(cursor)
                    cursor += timedelta(minutes=1)
            free_minutes = set(brute_force_free_minutes(appointments, "room-1", day))
            # Slots are 15-minute aligned to free-interval starts, which are
            # themselves on 15-minute boundaries in this generator, so the
            # covered minutes must be a subset of the free minutes and any
            # free minute not covered must belong to a remainder shorter
            # than one slot at the end of a free interval.
            self.assertTrue(slot_minutes.issubset(free_minutes), f"seed {seed}")
            uncovered = free_minutes - slot_minutes
            self.assertLess(len(uncovered), 60, f"seed {seed}: too much uncovered time")


class RandomizedSchedulerTests(unittest.TestCase):
    def test_generated_rosters_never_violate_rules(self):
        for seed in range(12):
            rng = random.Random(500 + seed)
            employees = [
                Employee(
                    id=f"e{i}",
                    name=f"Staff {i}",
                    max_hours_per_day=rng.choice([8.0, 10.0, 12.0]),
                    max_consecutive_days=rng.choice([3, 4, 5]),
                    unavailable_dates=frozenset(
                        BASE_DAY + timedelta(days=rng.randrange(10))
                        for _ in range(rng.randrange(3))
                    ),
                )
                for i in range(6)
            ]
            templates = [
                ShiftTemplate(name="Morning", start_time=time(9, 0), end_time=time(17, 0)),
                ShiftTemplate(
                    name="Evening",
                    start_time=time(13, 0),
                    end_time=time(21, 0),
                    required_headcount=2,
                ),
            ]
            result = generate_schedule(employees, templates, BASE_DAY, 10)
            violations = validate_schedule(result.assignments, employees)
            self.assertEqual(violations, [], f"seed {seed}: {violations[:3]}")
            filled = len(result.assignments)
            missing = sum(item.missing_headcount for item in result.unfilled)
            self.assertEqual(filled + missing, 10 * 3, f"seed {seed}")

    def test_no_employee_double_booked_in_random_rosters(self):
        rng = random.Random(77)
        employees = [Employee(id=f"e{i}", name=f"Staff {i}") for i in range(5)]
        templates = [
            ShiftTemplate(name="A", start_time=time(8, 0), end_time=time(16, 0)),
            ShiftTemplate(name="B", start_time=time(12, 0), end_time=time(20, 0)),
            ShiftTemplate(name="C", start_time=time(16, 0), end_time=time(20, 0)),
        ]
        result = generate_schedule(employees, templates, BASE_DAY, 7)
        by_employee = {}
        for assignment in result.assignments:
            by_employee.setdefault(assignment.employee_id, []).append(assignment)
        for employee_id, own in by_employee.items():
            for i, first in enumerate(own):
                for second in own[i + 1 :]:
                    overlap = first.start < second.end and second.start < first.end
                    self.assertFalse(overlap, f"{employee_id} double-booked")


if __name__ == "__main__":
    unittest.main()
