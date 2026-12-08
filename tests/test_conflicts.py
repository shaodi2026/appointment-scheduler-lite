import unittest
from datetime import datetime

from appointment_scheduler_lite.conflicts import (
    conflicting_appointments,
    detect_appointment_conflicts,
    has_conflict,
    overlaps,
)
from appointment_scheduler_lite.models import Appointment


def appt(appt_id, resource, start_hour, end_hour, employee=None):
    return Appointment(
        id=appt_id,
        resource_id=resource,
        customer_name="Customer",
        start=datetime(2026, 1, 5, start_hour, 0),
        end=datetime(2026, 1, 5, end_hour, 0),
        employee_id=employee,
    )


class ConflictTests(unittest.TestCase):
    def test_touching_endpoints_do_not_overlap(self):
        self.assertFalse(
            overlaps(
                datetime(2026, 1, 5, 9, 0),
                datetime(2026, 1, 5, 10, 0),
                datetime(2026, 1, 5, 10, 0),
                datetime(2026, 1, 5, 11, 0),
            )
        )

    def test_detects_overlap_on_same_resource(self):
        appointments = [appt("a1", "room-1", 9, 11), appt("a2", "room-1", 10, 12)]
        conflicts = detect_appointment_conflicts(appointments)
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0].overlap_minutes, 60.0)
        self.assertEqual((conflicts[0].first_id, conflicts[0].second_id), ("a1", "a2"))

    def test_different_resources_do_not_conflict(self):
        appointments = [appt("a1", "room-1", 9, 11), appt("a2", "room-2", 10, 12)]
        self.assertEqual(detect_appointment_conflicts(appointments), [])

    def test_employee_grouping(self):
        appointments = [
            appt("a1", "room-1", 9, 11, employee="e1"),
            appt("a2", "room-2", 10, 12, employee="e1"),
            appt("a3", "room-3", 10, 12, employee=None),
        ]
        conflicts = detect_appointment_conflicts(appointments, group_by="employee_id")
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0].group_key, "e1")

    def test_nested_appointments_all_pairwise(self):
        appointments = [
            appt("a1", "room-1", 9, 13),
            appt("a2", "room-1", 10, 12),
            appt("a3", "room-1", 11, 14),
        ]
        conflicts = detect_appointment_conflicts(appointments)
        self.assertEqual(len(conflicts), 3)

    def test_has_conflict_and_blockers(self):
        existing = [appt("a1", "room-1", 9, 11), appt("a2", "room-1", 11, 12)]
        candidate = appt("a3", "room-1", 10, 11)
        self.assertTrue(has_conflict(candidate, existing))
        blockers = conflicting_appointments(candidate, existing)
        self.assertEqual([item.id for item in blockers], ["a1"])
        free_candidate = appt("a4", "room-1", 12, 13)
        self.assertFalse(has_conflict(free_candidate, existing))

    def test_invalid_group_by_raises(self):
        with self.assertRaises(ValueError):
            detect_appointment_conflicts([], group_by="customer")


if __name__ == "__main__":
    unittest.main()
