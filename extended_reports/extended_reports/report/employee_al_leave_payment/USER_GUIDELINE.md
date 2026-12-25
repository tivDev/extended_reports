# Employee AL Leave Payment — User Guideline

## Purpose
This report shows **remaining Annual Leave (AL)** for each employee as of a selected date and calculates the **payment need to pay** based on the remaining leave.

## Filters
- **Company** (required): Company to report on.
- **As Of Date** (required): Date used to calculate remaining AL balance.
- **Employee Status**: Filter employees by status (default: Active).
- **Department**: Optional multi-select department filter.
- **Employee**: Optional multi-select employee filter.
- **View**: `Details` (department + employee rows) or `Summary` (department rows only).
- **Remaining AL**: `All`, `Has Remaining AL` (> 0), or `No Remaining AL` (<= 0).
- **Divisor Days**: Select `26`, `30`, or `Other` for daily rate calculation.
- **Custom Days**: Required when `Divisor Days` is `Other` (must be greater than 0).

## Calculation
- **Remaining AL** = remaining AL leave balance as of the selected date.
- **Base Salary** = latest submitted Salary Structure Assignment base (same company).
- **Daily Rate** = `Base Salary / Divisor Days`
- **Payment Need To Pay** = `Remaining AL * Daily Rate`

## Grouping / View
- Rows are grouped by **Department**.
- **Details** view shows department group rows and employee rows.
- **Summary** view shows only department rows.
- Department totals (Remaining AL / Payment Need To Pay) are calculated from the employees included by the current filters.
- Use **Expand All** / **Collapse All** buttons to expand or collapse department groups.

## Notes
- Only Leave Type **AL** is included.
- If an employee has no submitted Salary Structure Assignment base, Base/Daily Rate/Payment will be calculated as 0.
- Departments with no matching employees (after filters) are not shown.
