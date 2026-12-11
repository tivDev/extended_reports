# Asset Acquisition and Capitalization Register — User Guideline

Tracks submitted fixed assets and shows where they were acquired or capitalized from Purchase Invoices, Purchase Receipts, or Asset Capitalization records.

## 1. Purpose

| Item | Description |
| --- | --- |
| Report Type | Frappe Script Report |
| Mode | Read-only; no asset or accounting document is created or changed |
| Main Use | Trace how submitted fixed assets were acquired or capitalized by linking Assets to Purchase Invoices, Purchase Receipts, and Asset Capitalization records |
| Scope | Submitted Assets (`docstatus = 1`) in the selected company, with optional source/date/asset/category filters |
| Totals | `Add Total Row` is enabled for numeric columns |

## 2. Filters

| Filter | Required | Meaning |
| --- | --- | --- |
| **Company** | Yes | Limits Assets and source documents to this company. Defaults to the user's default Company. |
| **Source Type** | No | `All`, `Purchase Invoice`, `Purchase Receipt`, or `Asset Capitalization`. Default: `All`. Controls which source rows are included. |
| **From Date** | No | Start date for source document filtering. Default: 12 months before today. Applied to `Purchase Invoice.posting_date`, `Purchase Receipt.posting_date`, and `Asset Capitalization.posting_date`. |
| **To Date** | No | End date for source document filtering. Default: today. |
| **Asset** | No | Limits the report to one Asset. |
| **Asset Category** | No | Limits the report to Assets in the selected Asset Category. |

## 3. Column Guide

| Column | Meaning |
| --- | --- |
| **Asset** | The submitted Asset record. |
| **Asset Name** | Asset name/description from the Asset master. |
| **Asset Category** | Asset Category on the Asset. |
| **Company** | Company owning the Asset/source document. |
| **Source Type** | `Purchase Invoice`, `Purchase Receipt`, or `Asset Capitalization`. |
| **Purchase Invoice** | Linked Purchase Invoice when `Source Type` is Purchase Invoice. |
| **Purchase Receipt** | Linked Purchase Receipt when `Source Type` is Purchase Receipt. |
| **Asset Capitalization** | Linked Asset Capitalization when `Source Type` is Asset Capitalization. |
| **Source Date** | Posting date of the source document. |
| **Supplier** | Supplier from the Purchase Invoice or Purchase Receipt source. Blank for Asset Capitalization rows. |
| **Supplier Name** | Supplier name from the Purchase Invoice or Purchase Receipt source. |
| **Source Amount** | Amount from the source: PI `grand_total`, PR uses Asset `gross_purchase_amount`, Capitalization uses `total_value`. |
| **Gross Purchase Amount** | Asset `gross_purchase_amount` from the Asset record. |
| **Cost Center** | Asset cost center; for Capitalization rows, capitalization cost center is used when present. |
| **Asset Status** | Current Asset status (e.g., Submitted, Partially Depreciated, Fully Depreciated). |

## 4. Data Sources

| Source | Type | Used for |
| --- | --- | --- |
| `Asset` | DocType | Submitted assets, asset details, gross purchase amount, linked PI/PR, cost center, status. |
| `Purchase Invoice` | DocType | Submitted PI rows for assets with `purchase_invoice`; supplier, posting date, grand total. |
| `Purchase Receipt` | DocType | Submitted PR rows for assets with `purchase_receipt`; supplier, posting date. |
| `Asset Capitalization` | DocType | Submitted capitalizations where `target_asset` is in the filtered Asset set; posting date, total value, cost center. |

## 5. How to Read the Report

| Situation | What it means / what to do |
| --- | --- |
| Same Asset appears multiple times | The Asset may have multiple acquisition/capitalization sources, or you selected `Source Type = All`. Review each row's `Source Type` and source document. |
| Purchase Receipt row shows Source Amount equal to Gross Purchase Amount | The report uses the Asset's gross purchase amount for PR rows; verify the PR/item valuation if you need the receipt's own accounting total. |
| No rows returned | Confirm the Asset is submitted, belongs to the selected company, and its source document falls within the date range. |
| Source Type filter hides expected rows | Set `Source Type` to `All` to see every supported acquisition/capitalization source. |
| Capitalization row has no supplier | Asset Capitalization may not have a supplier; use the `Asset Capitalization` document for component/stock/service details. |

## 6. Where to Verify

| Check | Where to verify |
| --- | --- |
| Asset details and linked source | Asset form → `Purchase Invoice`, `Purchase Receipt`, `Gross Purchase Amount`, `Cost Center`, `Status` |
| Purchase Invoice total and supplier | Purchase Invoice form → Supplier, Posting Date, Grand Total, Items |
| Purchase Receipt details | Purchase Receipt form → Supplier, Posting Date, Items/valuation |
| Capitalization amount and target asset | Asset Capitalization form → Target Asset, Posting Date, Total Value, Stock/Service/Asset items |
| Accounting impact | `General Ledger` report filtered by the source voucher or Asset-related accounts |
| Asset lifecycle context | `Asset Activity` list/report for the Asset |