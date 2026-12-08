import unittest
from datetime import date, datetime, time

from appointment_scheduler_lite.availability import (
    compute_free_intervals,
    find_available_slots,
    find_earliest_slot,
    merge_intervals,
)
from appointment_scheduler_lite.models import Appointment

DAY = date(2026, 1, 5)


def appt(appt_id, resource, start, end):
    return Appointment(
        id=appt_id,
        resource_id=resource,
        customer_name="Customer",
        start=datetime(2026, 1, 5, start[0], start[1]),
        end=datetime(2026, 1, 5, end[0], end[1]),
    )


class AvailabilityTests(unittest.TestCase):
    def test_merge_intervals(self):
        merged = merge_intervals(
            [
                (datetime(2026, 1, 5, 10, 0), datetime(2026, 1, 5, 12, 0)),
                (datetime(2026, 1, 5, 9, 0), datetime(2026, 1, 5, 10, 0)),
                (datetime(2026, 1, 5, 14, 0), datetime(2026, 1, 5, 15, 0)),
            ]
        )
        self.assertEqual(
            merged,
            [
                (datetime(2026, 1, 5, 9, 0), datetime(2026, 1, 5, 12, 0)),
                (datetime(2026, 1, 5, 14, 0), datetime(2026, 1, 5, 15, 0)),
            ],
        )

    def test_free_intervals_around_busy(self):
        free = compute_free_intervals(
            [(datetime(2026, 1, 5, 10, 0), datetime(2026, 1, 5, 11, 0))],
            datetime(2026, 1, 5, 9, 0),
            datetime(2026, 1, 5, 12, 0),
        )
        self.assertEqual(
            free,
            [
                (datetime(2026, 1, 5, 9, 0), datetime(2026, 1, 5, 10, 0)),
                (datetime(2026, 1, 5, 11, 0), datetime(2026, 1, 5, 12, 0)),
            ],
        )

    def test_available_slots_skip_booked_time(self):
        appointments = [appt("a1", "room-1", (10, 0), (11, 0))]
        slots = find_available_slots(
            "room-1", DAY, appointments, working_start=time(9, 0), working_end=time(12, 0), slot_minutes=60
        )
        starts = [slot.start.strftime("%H:%M") for slot in slots]
        self.assertEqual(starts, ["09:00", "11:00"])

    def test_buffer_shrinks_availability(self):
        appointments = [appt("a1", "room-1", (10, 0), (11, 0))]
        slots = find_available_slots(
            "room-1",
            DAY,
            appointments,
            working_start=time(9, 0),
            working_end=time(13, 0),
            slot_minutes=30,
            buffer_minutes=30,
        )
        starts = [slot.start.strftime("%H:%M") for slot in slots]
        self.assertEqual(starts, ["09:00", "11:30", "12:00", "12:30"])

    def test_other_resource_appointments_ignored(self):
        appointments = [appt("a1", "room-2", (9, 0), (18, 0))]
        slots = find_available_slots("room-1", DAY, appointments, slot_minutes=60)
        self.assertEqual(len(slots), 9)

    def test_earliest_slot_rolls_to_next_day(self):
        appointments = [
            Appointment(
                id="a1",
                resource_id="room-1",
                customer_name="Customer",
                start=datetime(2026, 1, 5, 9, 0),
                end=datetime(2026, 1, 5, 18, 0),
            )
        ]
        slot = find_earliest_slot("room-1", appointments, 60, DAY, search_days=3)
        self.assertIsNotNone(slot)
        self.assertEqual(slot.start, datetime(2026, 1, 6, 9, 0))

    def test_earliest_slot_none_when_fully_booked(self):
        appointments = [
            Appointment(
                id=f"a{offset}",
                resource_id="room-1",
                customer_name="Customer",
                start=datetime(2026, 1, 5 + offset, 9, 0),
                end=datetime(2026, 1, 5 + offset, 18, 0),
            )
            for offset in range(3)
        ]
        self.assertIsNone(find_earliest_slot("room-1", appointments, 60, DAY, search_days=3))


if __name__ == "__main__":
    unittest.main()
