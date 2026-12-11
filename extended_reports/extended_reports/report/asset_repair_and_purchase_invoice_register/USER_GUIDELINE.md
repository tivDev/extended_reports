# Asset Repair and Purchase Invoice Register — User Guideline

Audits Asset Repairs against original asset Purchase Invoices and repair-related Purchase Invoices, including per-asset repair totals.

## 1. Purpose

| Item | Description |
| --- | --- |
| Report Type | Frappe Script Report |
| Mode | Read-only; no repair or invoice document is created or changed |
| Main Use | Audit Asset Repairs against the Asset's original Purchase Invoice and any repair-related Purchase Invoice, including per-asset repair totals |
| Scope | Submitted Asset Repair records in the selected company/date/asset/category/status filters |
| Totals | `Add Total Row` is enabled for numeric columns |

## 2. Filters

| Filter | Required | Meaning |
| --- | --- | --- |
| **Company** | Yes | Limits Asset Repairs and Assets to the selected company. Defaults to the user's default Company. |
| **From Date** | No | Start date for repair date filtering. Default: 12 months before today. The report uses `completion_date` or, if missing, `failure_date`. |
| **To Date** | No | End date for repair date filtering. Default: today. |
| **Asset** | No | Limits to one Asset. |
| **Asset Category** | No | Limits to Assets in the selected Asset Category. |
| **Repair Status** | No | Filters by Asset Repair status: blank (all), `Pending`, or `Completed`. |

## 3. Column Guide

| Column | Meaning |
| --- | --- |
| **Asset** | Repaired Asset. |
| **Asset Name** | Asset name from the Asset master. |
| **Asset Category** | Asset Category of the Asset. |
| **Company** | Company on the Asset/Repair. |
| **Asset Status** | Current Asset status. |
| **Asset Purchase Invoice** | Original Purchase Invoice linked on the Asset, if any. |
| **Asset PI Total** | Grand total of the Asset's original Purchase Invoice. |
| **Gross Purchase Amount** | Asset gross purchase amount. |
| **Asset Repair** | Asset Repair document. |
| **Failure Date** | Repair failure datetime. |
| **Completion Date** | Repair completion datetime. |
| **Repair Status** | Asset Repair status. |
| **Repair Cost** | Repair cost field from Asset Repair. |
| **Total Repair Cost** | `total_repair_cost`, or `repair_cost` if total is not set. |
| **Repairs** | Total number of submitted repairs for the same Asset within the filtered repair set. |
| **Asset Total Repair Cost** | Sum of repair costs for the same Asset within the filtered repair set. |
| **Repair Purchase Invoice** | Purchase Invoice linked on the Asset Repair, if any. |
| **Repair PI Total** | Grand total of the repair Purchase Invoice. |
| **Asset Total Repair PI** | Sum of distinct repair Purchase Invoice grand totals for the same Asset within the filtered repair set. |

## 4. Data Sources

| Source | Type | Used for |
| --- | --- | --- |
| `Asset Repair` | DocType | Submitted repair rows, repair dates/status/costs, repair Purchase Invoice link. |
| `Asset` | DocType | Asset details, status, gross purchase amount, original purchase invoice. |
| `Purchase Invoice` | DocType | Submitted PI grand totals for asset and repair Purchase Invoices. |

## 5. How to Read the Report

| Situation | What it means / what to do |
| --- | --- |
| Same Asset shows repeated **Repairs / Asset Total Repair Cost / Asset Total Repair PI** | These are asset-level totals repeated on each repair row for context. Use them for asset-level review, not as additional row sums. |
| **Repair Purchase Invoice** is blank | The repair may not have an external vendor invoice linked. Confirm whether the repair was internal or still pending invoicing. |
| **Asset Purchase Invoice** is blank | The asset may have been created without a PI link or acquired through another route. Verify the Asset acquisition source. |
| Repair date filter seems off | The report filters by `completion_date` or `failure_date`. A repair without either date is excluded when date filters are applied. |
| Asset Total Repair PI is less than expected | Distinct repair PIs are summed once per asset in the filtered set; confirm all repair PIs are submitted and linked on repairs. |

## 6. Where to Verify

| Check | Where to verify |
| --- | --- |
| Repair details | Asset Repair form → Asset, Failure/Completion Date, Status, Repair Cost, Total Repair Cost, Purchase Invoice |
| Original asset purchase | Asset form → Purchase Invoice, Gross Purchase Amount, Status |
| Repair vendor invoice | Purchase Invoice form → Supplier, Posting Date, Grand Total, related items/expenses |
| Accounting impact | `General Ledger` for repair expense/capitalization accounts and repair Purchase Invoice |
| Asset lifecycle context | `Asset Activity` and `Asset Lifecycle Transaction Register` |