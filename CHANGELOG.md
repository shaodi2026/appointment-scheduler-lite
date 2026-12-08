# Changelog

All notable changes to this project are documented in this file.

## [0.1.0] - 2026-01-05

### Added

- Shift roster generation with per-employee and global rules: maximum
  consecutive working days, maximum hours per day, minimum rest gap
  between shifts, required skills, and unavailable dates.
- Unfilled-slot reporting when no eligible employee can take a shift.
- Schedule validation that reports overlaps, daily-hours breaches,
  consecutive-day breaches, short rest gaps, and unavailable-date use.
- Appointment and shift conflict detection using a sweep line over
  sorted intervals, grouped by resource or employee.
- Availability search: free-interval computation, bookable slot listing
  with optional buffers, and earliest-slot lookup across days.
- CSV and Markdown export for rosters (including an employee-by-day
  pivot table) and appointments.
- Workload statistics: hours and shift counts per employee, hours per
  day, fairness summary, roster utilisation, and per-resource booking
  utilisation.
- Runnable example in `examples/demo.py` and a `unittest` suite that
  includes seeded randomised cross-checks against brute-force reference
  implementations.
