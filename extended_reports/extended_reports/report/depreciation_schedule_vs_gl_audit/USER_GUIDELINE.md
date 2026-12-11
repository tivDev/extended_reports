# Depreciation Schedule vs GL Audit — User Guideline

Compares Asset Depreciation Schedule rows with posted Journal Entry GL amounts to identify posted, pending, overdue, or mismatched depreciation.

## 1. Purpose

| Item | Description |
| --- | --- |
| Report Type | Frappe Script Report |
| Mode | Read-only audit report; no depreciation or GL document is created or changed |
| Main Use | Compare Asset Depreciation Schedule rows against posted Journal Entry GL amounts to identify posted, pending, overdue, or mismatched depreciation |
| Scope | Active Asset Depreciation Schedules (`docstatus < 2`, `status = Active`) and their Depreciation Schedule rows in the selected filters |
| Totals | `Add Total Row` is enabled for numeric columns |

## 2. Filters

| Filter | Required | Meaning |
| --- | --- | --- |
| **Company** | Yes | Limits depreciation schedules to the selected company. Defaults to the user's default Company. |
| **From Date** | No | Start of `Depreciation Schedule.schedule_date` range. Default: 12 months before today. |
| **To Date** | No | End of `Depreciation Schedule.schedule_date` range. Default: today. |
| **Asset** | No | Limits to one Asset. |
| **Asset Category** | No | Limits to Assets in the selected Asset Category. |
| **Finance Book** | No | Limits to a specific Finance Book on the Asset Depreciation Schedule. |
| **Posting Status** | No | `Posted`, `Overdue`, `Pending`, or `Mismatch`. Blank shows all computed statuses. |

## 3. Column Guide

| Column | Meaning |
| --- | --- |
| **Asset** | Asset on the depreciation schedule. |
| **Asset Name** | Asset name from Asset master. |
| **Asset Category** | Asset category from Asset master. |
| **Company** | Company on the depreciation schedule. |
| **Finance Book** | Finance Book on the depreciation schedule. |
| **Schedule Date** | Planned depreciation date from the Depreciation Schedule row. |
| **Scheduled Amount** | Planned depreciation amount from the schedule row. |
| **Journal Entry** | Linked Journal Entry, if the schedule row has been posted. |
| **GL Amount** | Net depreciation GL amount from GL Entries: `Sum(debit_in_account_currency) - Sum(credit_in_account_currency)` for matching JE/Asset depreciation account entries. |
| **Variance** | `Scheduled Amount - GL Amount` when a Journal Entry exists; otherwise `0`. |
| **Posting Status** | Computed status: `Posted`, `Overdue`, `Pending`, or `Mismatch`. |

## 4. Data Sources

| Source | Type | Used for |
| --- | --- | --- |
| `Asset Depreciation Schedule` | DocType | Active schedule parents, asset, finance book, company. |
| `Depreciation Schedule` | DocType (child rows) | Schedule date, depreciation amount, linked Journal Entry. |
| `Asset` | DocType | Asset name and asset category. |
| `GL Entry` + `Account` | DocType/query | Posted depreciation GL amount for JEs where voucher is Journal Entry, against voucher is Asset, account type is Depreciation, and GL is not cancelled. |

## 5. How to Read the Report

| Situation | What it means / what to do |
| --- | --- |
| **Pending** | No Journal Entry is linked and schedule date is today or in the future. Monitor for upcoming posting. |
| **Overdue** | No Journal Entry is linked and schedule date is before today. Investigate why depreciation was not posted. |
| **Posted** | Journal Entry exists and variance is within 0.01. Schedule and GL are aligned. |
| **Mismatch** | Journal Entry exists but scheduled amount and GL amount differ by more than 0.01. Review JE lines, account type, against asset, and cancellations. |
| GL Amount is 0 with a Journal Entry | The JE may not have matching depreciation-account GL lines against the Asset as expected; inspect the JE and GL filters. |
| Missing expected rows | Check schedule status (`Active`), docstatus, date range, finance book, and asset/category filters. |

## 6. Where to Verify

| Check | Where to verify |
| --- | --- |
| Schedule row and linked JE | Asset form → Finance Books / Depreciation Schedule; or Asset Depreciation Schedule and its Depreciation Schedule rows |
| Journal Entry posting | Journal Entry form linked in the report → posting date, accounts, against asset references |
| GL impact | `General Ledger` filtered by Voucher Type `Journal Entry`, Voucher No, and Asset-related depreciation accounts |
| Depreciation account configuration | Asset Category / Company depreciation account setup and Account `Account Type = Depreciation` |
| Asset status and depreciation history | Asset form → depreciation-related fields, status, and `Asset Activity` |