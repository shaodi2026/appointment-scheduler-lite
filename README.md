# appointment-scheduler-lite

Zero-dependency Python 3.11+ library for the two scheduling jobs service
businesses repeat every week: building staff rosters that respect rest
and hours rules, and checking customer appointments for conflicts and
open slots.

It covers cafes, salons, clinics, repair shops, tutoring centres, and
any small team that plans shifts in a spreadsheet today and discovers
double-bookings after the fact.

## What it does

- **Roster generation** — greedy assignment across shift templates with
  per-employee and global rules: maximum consecutive working days,
  maximum hours per day, minimum rest gap between shifts, required
  skills, and unavailable dates. Workload is spread by always
  considering the employee with the fewest accumulated hours first.
- **Unfilled-slot reporting** — slots nobody can legally take are
  returned with a reason instead of being silently dropped, so a
  manager sees exactly where cover is missing.
- **Schedule validation** — re-checks any roster (including hand-made
  ones) and lists overlaps, daily-hours breaches, consecutive-day
  breaches, short rest gaps, and assignments on unavailable dates.
- **Appointment conflict detection** — sweep-line overlap detection
  grouped by resource (room, chair, bay) or by employee, returning the
  exact overlap window for every conflicting pair.
- **Availability search** — free-interval computation inside a working
  day, bookable slot listing with optional buffers between bookings,
  and earliest-slot lookup across a range of days.
- **Export** — CSV and Markdown for rosters (including an
  employee-by-day pivot table) and for appointments.
- **Statistics** — hours and shift counts per employee, hours per day,
  a fairness summary (min, max, mean, standard deviation, range),
  roster utilisation against theoretical capacity, and per-resource
  booked utilisation with overlaps merged so double-booked time is
  never counted twice.

## Installation

No third-party packages are required. Python 3.11 or newer is enough.

From a checkout, either install it:

```bash
pip install .
```

or run it straight from the source tree:

```bash
PYTHONPATH=src python3 examples/demo.py
```

## Quick start

```python
from datetime import date, time

from appointment_scheduler_lite import (
    Employee,
    ShiftTemplate,
    generate_schedule,
    schedule_to_markdown,
)

employees = [
    Employee(id="e1", name="Alice", skills=frozenset({"barista"})),
    Employee(id="e2", name="Ben"),
    Employee(id="e3", name="Cara"),
]
templates = [
    ShiftTemplate(name="Morning", start_time=time(9, 0), end_time=time(17, 0)),
    ShiftTemplate(name="Evening", start_time=time(13, 0), end_time=time(21, 0)),
]

result = generate_schedule(employees, templates, date(2026, 1, 5), 7)
print(schedule_to_markdown(result.assignments, employees, date(2026, 1, 5), 7))
print("Unfilled:", result.unfilled)
```

## Real example output

Running `PYTHONPATH=src python3 examples/demo.py` produces exactly
this output:

```text
=== Weekly roster (2026-01-05 to 2026-01-11) ===
| Employee | 01-05 | 01-06 | 01-07 | 01-08 | 01-09 | 01-10 | 01-11 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Alice | Morning | Evening | - | Morning | Evening | - | Morning |
| Ben | Evening | - | Morning | Evening | - | Morning | Evening |
| Cara | - | Morning | Evening | - | Morning | Evening | - |
Assignments: 14
Unfilled slots: 0
Rule violations: 0

=== Hours per employee ===
Alice: 40.0h
Ben: 40.0h
Cara: 32.0h
Fairness: min=32.0h max=40.0h mean=37.3h range=8.0h

=== Appointment conflicts on 2026-01-05 ===
a1 overlaps a2 on room-1 for 30 minutes

=== Available 60-minute slots for room-1 on 2026-01-05 ===
09:00-10:00
11:30-12:30
14:00-15:00
15:00-16:00
16:00-17:00
17:00-18:00
```

The demo builds a one-week roster for three staff across Morning and
Evening shifts, reports hours and fairness, flags a deliberate
double-booking between appointments `a1` and `a2`, and lists the
60-minute slots still open for `room-1`.

## API overview

| Area | Entry points |
| --- | --- |
| Models | `Employee`, `ShiftTemplate`, `ShiftAssignment`, `Appointment`, `TimeSlot`, `SchedulingRules` |
| Rostering | `generate_schedule`, `validate_schedule` |
| Conflicts | `detect_appointment_conflicts`, `detect_shift_conflicts`, `has_conflict`, `conflicting_appointments`, `overlaps` |
| Availability | `find_available_slots`, `find_earliest_slot`, `compute_free_intervals`, `merge_intervals`, `is_employee_available` |
| Export | `schedule_to_csv`, `schedule_to_markdown`, `appointments_to_csv`, `appointments_to_markdown` |
| Statistics | `hours_per_employee`, `shift_count_per_employee`, `hours_per_day`, `fairness_report`, `roster_utilization`, `appointment_stats`, `resource_utilization` |

Intervals are half-open: a shift ending at 17:00 and another starting
at 17:00 do not conflict. Overnight shifts (end time at or before the
start time) roll into the next calendar day.

## Testing

```bash
PYTHONPATH=src:. python3 -m unittest discover -s tests
```

The suite covers models, roster rules, conflict detection,
availability, export formats, and statistics. It also includes seeded
randomised cross-checks in `tests/test_randomized.py`: the sweep-line
conflict detector is compared against an independent O(n^2) all-pairs
reference across 25 seeds, availability output is compared against a
minute-by-minute brute-force reference, and randomly generated rosters
are validated to contain zero rule violations.

## Limitations

- Roster generation is greedy, not an optimiser. It produces a valid,
  reasonably balanced roster quickly, but it does not search for a
  globally optimal one and can leave a slot unfilled in tight cases
  where a smarter backtracking search would succeed. Unfilled slots
  are always reported so the gap is visible.
- Times are naive local datetimes. There is no timezone or
  daylight-saving handling; callers working across timezones should
  normalise to one timezone before calling.
- Rules cover consecutive days, daily hours, rest gaps, skills, and
  unavailable dates. Weekly hour caps, employee shift preferences,
  and seniority weighting are not built in yet.
- There is no persistence layer, calendar sync, or notification
  system. The library returns plain dataclasses and strings that a
  caller can store or send however they like.
- Availability slots are aligned to the start of each free interval,
  not to wall-clock boundaries such as the hour, unless the free
  interval itself starts on such a boundary.

## Monetisation: automation services

The intended commercial use is selling scheduling automation to small
service businesses rather than selling the library itself:

- **Roster automation setup** — a one-off service that turns a shop's
  spreadsheet rules (staff, shift patterns, rest rules, days off) into
  a script built on this library that regenerates next week's roster
  and exports it as CSV or Markdown for the team chat. The library's
  rule validation is the selling point: the output is guaranteed to
  respect the agreed caps, and missing cover is flagged before the
  week starts instead of during it.
- **Booking conflict audits** — run `detect_appointment_conflicts`
  over a client's existing bookings export to find double-bookings,
  then wire `find_available_slots` into their intake form or chat bot
  so new bookings only land in genuinely free slots.
- **Recurring reporting** — scheduled jobs that email the manager a
  weekly fairness and utilisation summary (`fairness_report`,
  `roster_utilization`) to support payroll checks and hiring
  decisions.
- **Integration work** — connecting the core to calendars, POS
  exports, or messaging tools is billable glue work; the zero
  dependency core keeps deployment trivial on a client's machine or a
  small VPS.

Because the core is MIT-licensed and dependency-free, it can be
embedded in paid client deliverables without licence friction, and
support or customisation (extra rules, new export formats) is where
the margin lives.

## Roadmap

- Backtracking roster search for tight staffing cases where the greedy
  pass leaves slots unfilled.
- Weekly hour caps and employee preference weights in the rule set.
- Timezone-aware datetimes with explicit DST behaviour.
- iCalendar (`.ics`) export for rosters and appointments.
- A small command-line interface for generating a roster from a JSON
  staff file.

## Licence

MIT. See [LICENSE](LICENSE).
