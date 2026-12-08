"""appointment-scheduler-lite: shift rosters and appointment scheduling."""

from .availability import (
    compute_free_intervals,
    find_available_slots,
    find_earliest_slot,
    is_employee_available,
    merge_intervals,
)
from .conflicts import (
    conflicting_appointments,
    detect_appointment_conflicts,
    detect_shift_conflicts,
    has_conflict,
    overlaps,
)
from .export import (
    appointments_to_csv,
    appointments_to_markdown,
    schedule_to_csv,
    schedule_to_markdown,
)
from .models import (
    Appointment,
    Conflict,
    Employee,
    ScheduleResult,
    SchedulingRules,
    ShiftAssignment,
    ShiftTemplate,
    TimeSlot,
    UnfilledSlot,
    Violation,
)
from .scheduler import generate_schedule, validate_schedule
from .stats import (
    appointment_stats,
    fairness_report,
    hours_per_day,
    hours_per_employee,
    resource_utilization,
    roster_utilization,
    shift_count_per_employee,
)

__version__ = "0.1.0"

__all__ = [
    "Appointment",
    "Conflict",
    "Employee",
    "ScheduleResult",
    "SchedulingRules",
    "ShiftAssignment",
    "ShiftTemplate",
    "TimeSlot",
    "UnfilledSlot",
    "Violation",
    "__version__",
    "appointment_stats",
    "appointments_to_csv",
    "appointments_to_markdown",
    "compute_free_intervals",
    "conflicting_appointments",
    "detect_appointment_conflicts",
    "detect_shift_conflicts",
    "fairness_report",
    "find_available_slots",
    "find_earliest_slot",
    "generate_schedule",
    "has_conflict",
    "hours_per_day",
    "hours_per_employee",
    "is_employee_available",
    "merge_intervals",
    "overlaps",
    "resource_utilization",
    "roster_utilization",
    "schedule_to_csv",
    "schedule_to_markdown",
    "shift_count_per_employee",
    "validate_schedule",
]
