# Asset Lifecycle Transaction Register — User Guideline

Provides a consolidated timeline of asset lifecycle events, including movements, repairs, value adjustments, capitalizations, sales, and optional activity logs.

## 1. Purpose

| Item | Description |
| --- | --- |
| Report Type | Frappe Script Report |
| Mode | Read-only; no lifecycle document is created or changed |
| Main Use | View a consolidated timeline of key asset lifecycle events across movements, repairs, value adjustments, capitalizations, sales, and optional activity logs |
| Scope | Submitted Assets in the selected company; transaction rows come from submitted source documents (and Asset Activity when included) |
| Totals | `Add Total Row` is enabled for numeric columns |

## 2. Filters

| Filter | Required | Meaning |
| --- | --- | --- |
| **Company** | Yes | Limits Assets and most source documents to the selected company. Defaults to the user's default Company. |
| **From Date** | No | Start date filter. Default: 12 months before today. Applied per source doctype using its transaction/posting/completion/failure/date field. |
| **To Date** | No | End date filter. Default: today. |
| **Asset** | No | Limits to one Asset. |
| **Asset Category** | No | Limits to Assets in the selected category. |
| **Transaction Type** | No | `All`, `Movement`, `Repair`, `Value Adjustment`, `Capitalization`, `Sale`, or `Activity`. Default: `All`. |
| **Include Asset Activity Log** | No | When checked and `Transaction Type` is `All`, includes `Asset Activity` rows. If `Transaction Type` is `Activity`, activity rows are included regardless of this checkbox. |

## 3. Column Guide

| Column | Meaning |
| --- | --- |
| **Date** | Event date from the source document (movement transaction date, repair completion/failure date, adjustment date, capitalization posting date, sale posting date, or activity date). |
| **Asset** | Asset affected by the event. |
| **Asset Name** | Asset name from the Asset master. |
| **Transaction Type** | `Movement`, `Repair`, `Value Adjustment`, `Capitalization`, `Sale`, or `Activity`. |
| **Document** | Source document reference (Dynamic Link based on document type). |
| **Description** | Short event description, such as movement purpose, repair status/capitalized flag, adjustment account/new value, capitalization cost center, sale customer, or activity subject. |
| **From Location** | Source location for Asset Movement rows. |
| **To Location** | Target location for Asset Movement rows. |
| **From Employee** | Source custodian/employee for Asset Movement rows. |
| **To Employee** | Target custodian/employee for Asset Movement rows. |
| **Amount** | Monetary amount where applicable: repair cost, adjustment difference, capitalization total value, sale amount. |
| **User** | User from Asset Activity rows. |
| **Company** | Asset company. |

## 4. Data Sources

| Source | Type | Used for |
| --- | --- | --- |
| `Asset` | DocType | Submitted asset scope and asset name/company mapping. |
| `Asset Movement` / `Asset Movement Item` | DocType | Movement events, purpose, locations, employees. |
| `Asset Repair` | DocType | Repair events, status, capitalized/expensed indicator, repair cost. |
| `Asset Value Adjustment` | DocType | Value adjustment events, difference amount, difference account, new asset value. |
| `Asset Capitalization` | DocType | Capitalization events targeting an asset; total value and cost center. |
| `Sales Invoice` / `Sales Invoice Item` | DocType | Asset sale events from submitted non-return invoices. |
| `Asset Activity` | DocType | Optional audit/activity log entries (subject, user, date). |

## 5. How to Read the Report

| Situation | What it means / what to do |
| --- | --- |
| You only see business transactions, not activity logs | `Include Asset Activity Log` is unchecked while `Transaction Type` is `All`. Check it or set `Transaction Type` to `Activity`. |
| A repair shows `Capitalized` or `Expensed` | The description reflects `Asset Repair.capitalize_repair_cost`. Verify the repair's accounting treatment and related PI/JE if needed. |
| Movement rows have location/employee changes | Use the Movement document to inspect purpose and full item-level transfer details. |
| No rows for a date range | Each source uses its own date field; confirm the relevant document date falls within From/To Date. |
| Rows are sorted unexpectedly | The report sorts by `Date`, then `Document`. |

## 6. Where to Verify

| Check | Where to verify |
| --- | --- |
| Movement details | Asset Movement form → Purpose, Transaction Date, Assets table (source/target location, from/to employee) |
| Repair details and cost treatment | Asset Repair form → Failure/Completion Date, Repair Status, Repair Cost, Capitalize Repair Cost, Purchase Invoice |
| Value adjustment posting | Asset Value Adjustment form and related Journal Entry / `General Ledger` |
| Capitalization details | Asset Capitalization form → Target Asset, Posting Date, Total Value, cost center |
| Asset sale details | Sales Invoice form → Asset-linked item row, posting date, customer, amount |
| Activity log | `Asset Activity` list filtered by Asset |