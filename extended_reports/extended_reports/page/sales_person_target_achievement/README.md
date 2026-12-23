# Sales Person Target Achievement (Page) — Developer README

## Overview
This Desk page compares **Sales Person Target** vs **Actual** performance using Chart.js cards.

- App: `extended_reports`
- Page: `sales-person-target-achievement`
- Location: `apps/extended_reports/extended_reports/extended_reports/page/sales_person_target_achievement/`

The page is filter-driven and renders one Sales Person section per visible Sales Person. Each section contains item chart cards (paired bars: **Target** vs **Actual**).

## Files
- `sales_person_target_achievement.json` — Page definition (Desk page metadata)
- `sales_person_target_achievement.js` — UI logic (filters, API calls, chart rendering)
- `sales_person_target_achievement.html` — Page layout/template mounts
- `sales_person_target_achievement.css` — Page styles
- `api.py` — Whitelisted backend methods (targets/actuals/chart data, guideline)
- `GUIDELINE.md` — End-user guideline (shown in page dialog)
- `README.md` — Developer guide (this file)

## UI Behavior (Current)

### Filters
- `Period Type` (Select, required): `Yearly | Semester | Quarterly | Monthly` (default: `Yearly`)
- `Fiscal Year` (Link: Fiscal Year, required): default = current calendar year (`new Date().getFullYear()`)
- `Sales Person` (Link: Sales Person, optional): empty = all enabled sales persons (with matching/rolled data)
- `Measure By` (Select, required): `Quantity | Amount` (default: `Quantity`)
- `Hierarchy Sum` (Select, required): `Include Own + Children | Children Only | Own Only`

### Card Visibility by Measure By
- `Quantity` mode: shows **Lead** and **Opportunity** cards only
- `Amount` mode: shows **Quotation**, **Sales Order**, **Sales Invoice** cards only

### Charts
- Chart library: **Chart.js** (loaded dynamically from CDN on demand)
- Chart type: **bar**
- Each item card renders **2 datasets**:
  - `Target` (color `#03045e`)
  - `Actual` (color `#d90429`)
- Tooltip:
  - Formats values by item type (Amount items use currency, count items use number)
  - For `Actual`, appends percentage: `(Actual / Target * 100)`; shows `(N/A)` when no actual or target is 0

## Data Source

### Target Source (Customized)
Targets come from Sales Person child table `target_team` (DocType: `Target Doc`).

Relevant fields used:
- `item_group` (Lead / Opportunity / Quotation / Sales Order / Sales Invoice)
- `fiscal_year`
- `target_qty`
- `target__amount`
- `target_distribution` (Link to `Monthly Distribution`)

### Actual Source (Transactional Doctypes)
Actuals are queried from doctypes (resolved dynamically for Lead naming):
- Lead / Request Create Customer (fallback)
- Opportunity
- Quotation
- Sales Order
- Sales Invoice

Actual matching uses document field `sales_person` (customized schema assumption in this workspace).

## Backend API (`api.py`)

### `get_sales_person_target_details(...)`
Primary method used by the page.

**Args**
- `sales_person` (optional)
- `fiscal_year` (required for data)
- `measure_by` (`Quantity|Amount`)
- `period_type` (`Yearly|Semester|Quarterly|Monthly`)
- `hierarchy_sum` (`Include Own + Children|Children Only|Own Only`)

**Returns (high level)**
- page/filter echo (`sales_person`, `fiscal_year`, `measure_by`, `period_type`, `hierarchy_sum`)
- `sales_persons[]` (rows for rendering cards)
  - `sales_person`, `sales_person_name`, `is_group`
  - `targets` (own target rows in fiscal year)
  - `charts` (per period type)
  - `chart` (selected period type convenience)

Each chart object contains:
- `labels` (e.g. `Year`, `S1/S2`, `Q1-Q4`, `Jan-Dec`)
- `datasets` (Target values per item group)
- `actual_datasets` (Actual values per item group)

### `get_summary_counts(...)`
Returns top summary counts (Lead/Opportunity/Quotation/Sales Order/Sales Invoice) for the fiscal year (and optional sales person). Used by the top cards.

### `get_target_distribution_chart_data(...)`
Legacy/utility endpoint for aggregate chart data (not the per-sales-person card source).

### `get_guideline()`
Reads `GUIDELINE.md` and returns rendered HTML for the page dialog.

## Target Calculation Rules

### Measure By
- `Quantity` → use `target_qty`
- `Amount` → use `target__amount`

### Period Split (Monthly Distribution)
Targets are split by `target_distribution` (Monthly Distribution Percentage rows).

- `Quantity` uses `percentage_allocation`
- `Amount` uses `percentage_allocation_amount`

Period mapping:
- `Monthly`: 12 buckets (Jan-Dec)
- `Quarterly`: Q1-Q4 (sum of 3 months each)
- `Semester`: S1-S2 (sum of 6 months each)
- `Yearly`: single total (sum of all 12)

Fallbacks:
- Missing/invalid distribution, or invalid percentage total → even split (`100/12` per month)

## Actual Calculation Rules

### Common Filters
- Fiscal Year date range from `Fiscal Year.year_start_date` / `year_end_date`
- Sales Person scope via `d.sales_person in (...)` (when scope applies)

### Per Item Rules
- **Lead** (or `Request Create Customer` fallback doctype): `COUNT`, `creation` between FY start/end datetime, `docstatus != 2`
- **Opportunity**: `COUNT`, `creation` between FY start/end datetime, `docstatus != 2`
- **Quotation**: `SUM(grand_total)`, `transaction_date` between FY start/end date, `docstatus = 1`
- **Sales Order**: `SUM(grand_total)`, `transaction_date` between FY start/end date, `docstatus = 1`
- **Sales Invoice**: `SUM(grand_total)`, `posting_date` between FY start/end date, `docstatus = 1`

Notes:
- Queries group by document to avoid duplicate sums when joins/conditions apply.
- Lead doctype is resolved with priority: `Lead` then `Request Create Customer`.

## Hierarchy Rollup (Sales Person Chart Cards)

Sales Persons are treated as a nested set (`lft`, `rgt`, `parent_sales_person`).

### Modes
- `Own Only`: own rows only
- `Children Only`: direct children rolled values (bottom-up)
- `Include Own + Children`: own + direct children rolled values

### Important Fallback / Composition Rule
- Rollup is computed **bottom-up** (children first).
- If a node has **no children/descendant rolled data**, fallback to **own data** (for both children-related modes).
- Parent "Children Only" uses **children’s rolled values**, not raw descendant rows directly.

This prevents double-counting in multi-level trees.

## Flow Diagram (Request / Render)

```mermaid
flowchart TD
    A[User opens Sales Person Target Achievement page] --> B[JS initializes filters/defaults]
    B --> C[User changes filters / clicks Refresh]
    C --> D[fetch_summary_counts()]
    C --> E[fetch_target_details()]

    D --> F[API: get_summary_counts]
    F --> G[Top summary cards rendered]

    E --> H[API: get_sales_person_target_details]
    H --> I[Load enabled Sales Persons + target_team rows]
    I --> J[Filter rows by Fiscal Year]
    J --> K[Build bottom-up hierarchy rollup]
    K --> L[Split target by Monthly Distribution<br/>Qty: percentage_allocation<br/>Amount: percentage_allocation_amount]
    K --> M[Compute actuals per period<br/>Lead/Opp count, Q/SO/SI grand_total sum]
    L --> N[Build chart datasets per period type]
    M --> N
    N --> O[Return sales_persons[] with charts]
    O --> P[JS renders Sales Person cards]
    P --> Q[Render 2/3 item chart cards based on Measure By]
    Q --> R[Chart.js draws Target vs Actual bars]
```

## Hierarchy Rollup Diagram (Example)

```mermaid
flowchart TB
    ST[Sales Team<br/>own=0] --> AA[AA<br/>own=200]
    ST --> BB[BB<br/>own=120]
    AA --> A001[A-001<br/>own=300]

    subgraph Children_Only_Result [Children Only Result]
        R1[A-001 = 300]
        R2[AA = 300]
        R3[BB = 120]
        R4[Sales Team = 420]
    end
```

Interpretation:
- `AA (Children Only)` = rolled child `A-001` = `300`
- `BB` has no children => fallback to own = `120`
- `Sales Team (Children Only)` = `AA rolled + BB rolled = 420`

## Debugging / Verification

### Frontend
- Open browser DevTools console and look for `[SPTA]` logs.
- Verify filter changes trigger fetches and chart rerenders.
- Check tooltip percentage on `Actual` bars.

### Backend (read-only)
- Use `bench --site gad.local console` for safe inspection of target rows/distributions.
- Validate a Sales Person’s `target_team` rows (`item_group`, `fiscal_year`, `target_qty`, `target__amount`, `target_distribution`).

### Common Checks
- If charts don’t update after JS/CSS changes: hard refresh / clear cache.
- If Fiscal Year naming differs from calendar year, default may not match a real record.
- If customizations differ (doctype names/fields), update the API mappings accordingly.

## Notes / Assumptions
- This page currently uses customized field names (`target_team`, `target__amount`, `percentage_allocation_amount`) present in this workspace.
- “Actual” uses `sales_person` field on transactional doctypes (not Sales Team child table) per current workspace rule.
- Top summary counts and per-card actuals are related but not identical in all semantics; review both when changing logic.