# Asset Disposal and Invoice Register — User Guideline

Reviews asset disposals made through submitted Sales Invoices and compares sale amounts against net book value to highlight gain or loss.

## 1. Purpose

| Item | Description |
| --- | --- |
| Report Type | Frappe Script Report |
| Mode | Read-only; no Sales Invoice or Asset record is created or changed |
| Main Use | Review assets sold through submitted Sales Invoices and compare sale amount against net book value to identify gain or loss |
| Scope | Submitted, non-return Sales Invoice item rows where an Asset is linked; filtered by company/date/customer/asset/category |
| Totals | `Add Total Row` is enabled for numeric columns |

## 2. Filters

| Filter | Required | Meaning |
| --- | --- | --- |
| **Company** | Yes | Limits Sales Invoices to the selected company. Defaults to the user's default Company. |
| **From Date** | No | Start of Sales Invoice `posting_date` range. Default: 12 months before today. |
| **To Date** | No | End of Sales Invoice `posting_date` range. Default: today. |
| **Asset** | No | Limits results to one Asset. |
| **Asset Category** | No | Limits results to Assets in the selected category. |
| **Customer** | No | Limits results to Sales Invoices for the selected Customer. |

## 3. Column Guide

| Column | Meaning |
| --- | --- |
| **Asset** | The Asset linked on the Sales Invoice Item. |
| **Asset Name** | Asset name from the Asset master. |
| **Asset Category** | Asset Category of the Asset. |
| **Sales Invoice** | Submitted Sales Invoice containing the asset sale row. |
| **Customer** | Customer on the Sales Invoice. |
| **Customer Name** | Customer name from the Sales Invoice. |
| **Posting Date** | Sales Invoice posting date. |
| **Disposal Date** | Asset disposal date from the Asset record. |
| **Item Code** | Item sold on the Sales Invoice row. |
| **Qty** | Quantity sold on the invoice row. |
| **Sale Rate** | Invoice row rate. |
| **Sale Amount** | Invoice row amount. |
| **Net Book Value** | `Asset.value_after_depreciation`, or if unavailable, `gross_purchase_amount - opening_accumulated_depreciation`. |
| **Gain / Loss** | `Sale Amount - Net Book Value`. Positive means gain; negative means loss. |
| **Disposal Account** | Sales Invoice Item `income_account` used as the disposal/account reference in the report. |
| **Asset Status** | Current Asset status. |
| **Company** | Sales Invoice company. |

## 4. Data Sources

| Source | Type | Used for |
| --- | --- | --- |
| `Sales Invoice` | DocType | Submitted, non-return invoices; customer, posting date, company. |
| `Sales Invoice Item` | DocType | Asset-linked invoice rows; item, qty, rate, amount, income account. |
| `Asset` | DocType | Asset name/category/status/disposal date and net book value fields. |

## 5. How to Read the Report

| Situation | What it means / what to do |
| --- | --- |
| **Gain / Loss** is positive | The sale amount exceeded the computed net book value. Verify disposal accounting and gain posting in GL. |
| **Gain / Loss** is negative | The sale amount was below net book value. Verify loss posting and disposal details. |
| **Disposal Date** is blank | The invoice row is linked to an asset, but the Asset may not have a disposal date recorded as expected. Review the Asset lifecycle. |
| No rows returned | Confirm the Sales Invoice is submitted, not a return, has an Asset-linked item row, and matches filters. |
| Net Book Value looks unexpected | Check `value_after_depreciation`, `gross_purchase_amount`, and `opening_accumulated_depreciation` on the Asset; also review depreciation history. |

## 6. Where to Verify

| Check | Where to verify |
| --- | --- |
| Sale document and asset row | Sales Invoice form → Items table → `Asset`, `Item Code`, `Qty`, `Rate`, `Amount`, `Income Account` |
| Asset disposal status and NBV fields | Asset form → `Disposal Date`, `Status`, `Gross Purchase Amount`, `Opening Accumulated Depreciation`, `Value After Depreciation` |
| Disposal accounting entries | `General Ledger` report filtered by Sales Invoice voucher or asset disposal accounts |
| Asset lifecycle audit | `Asset Activity` list for the Asset |
| Linked depreciation impact | `Depreciation Schedule vs GL Audit` / Asset depreciation schedule and Journal Entries |