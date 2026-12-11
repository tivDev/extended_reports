# Warehouse Item Stock Tree — User Guideline

Displays a warehouse-to-item stock tree with current quantity, availability, reservations, valuation, and replenishment indicators.

## 1. Purpose

| Item | Description |
| --- | --- |
| Report Type | Frappe Script Report with tree view |
| Structure | `Warehouse` → `Item` |
| Mode | Read-only; no stock document is created or changed |
| Main Use | Check item location, warehouse quantity, available quantity, stock value, and transaction freshness |
| Scope | Current company warehouse tree; optionally filtered to one warehouse and its children |

## 2. Filters

| Filter | Required | Meaning |
| --- | --- | --- |
| **Company** | Yes | Limits warehouses to this company. |
| **Warehouse** | No | Shows the selected warehouse and all child warehouses. Leave blank to show the whole company. |
| **From Date** | No | Start of the reporting period for **Qty Out**. **Qty Out** counts movements from this date onward. Leave blank to include all past outgoing transactions in **Qty Out**. |
| **To Date** | No | As-of/end date for the report. **Available Qty**, **Valuation Rate**, **Stock Value**, **Company Stock Qty**, **Company Stock Value**, and **Last Transaction Datetime** are calculated as of this date. **Qty Out** counts movements up to this date. Leave blank to use current data. |
| **Include Zero Stock** | No | When checked, item rows with zero as-of quantity are shown. When unchecked, they are hidden. |

## 3. Column Guide

| Column | Meaning | Shown On |
| --- | --- | --- |
| **Warehouse / Item** | Tree label. A warehouse row is a parent; an item row is its child. | Both |
| **Item Code** | The stock item code. | Item |
| **UOM** | Stock unit of measure from the Item master. | Item |
| **Company Stock Qty** | Total as-of quantity of the item across all warehouses of the selected company. | Item |
| **Opening Qty** | `Available Qty + Qty Out` for the same row. | Both |
| **Opening Amount** | `Stock Value + Amount Out` for the same row. | Both |
| **Available Qty** | As-of on-hand quantity from Stock Ledger Entries for the item and warehouse. | Both |
| **Qty Out** | Total outgoing quantity from Stock Ledger Entries (`actual_qty < 0`) for the item and warehouse in the selected date range, shown as a **positive** value. Stock Entries with purpose **Material Transfer** are excluded. | Both |
| **Amount Out** | Absolute outgoing stock value from Stock Ledger Entry `stock_value_difference` for the same outgoing entries counted in **Qty Out**, shown as a **positive** currency value. | Both |
| **Last Transaction Datetime** | Latest Stock Ledger Entry posting datetime for that item and warehouse, within the selected **To Date** when provided. | Item |
| **Valuation Rate** | As-of valuation rate from Stock Ledger Entry valuation calculation. | Item |
| **Stock Value** | `Available Qty × Valuation Rate` at the as-of date. Warehouse rows show the rolled-up value of their children. | Both |
| **Company Stock Value** | Total as-of `quantity × valuation rate` for the item across all company warehouses. | Item |
| **Warehouse** | Hidden helper field used by the tree structure. | Hidden |
| **Indent** | Hidden helper field used to indent item rows under their warehouse. | Hidden |

## 4. Data Sources

| Source | Type | Used for |
| --- | --- | --- |
| `Warehouse` | DocType | Builds the tree structure and resolves parent/child warehouses. |
| `Bin` | DocType | Finds which item codes exist in which warehouses. Current quantity is not taken from `Bin.actual_qty`. |
| `Item` | DocType | Supplies `stock_uom`. |
| `Stock Ledger Entry` | DocType | Supplies as-of quantity, valuation rate, last transaction datetime, and period-based `Qty Out` and `Amount Out` (`stock_value_difference`) movement totals. |
| `get_stock_balance()` | Function | Reads Stock Ledger Entries to calculate quantity and valuation rate at a given posting date/time. Source: `erpnext.stock.utils`. |

## 5. How to Read the Report

| Situation | What it means / what to do |
| --- | --- |
| Expand a warehouse row | Shows the items stored in that warehouse. |
| Warehouse row totals | `Available Qty`, `Opening Qty`, `Opening Amount`, `Qty Out`, `Amount Out`, and `Stock Value` are rolled up from child rows. |
| Company-wide columns | `Company Stock Qty` and `Company Stock Value` appear only on item rows to avoid double counting. |
| `From Date` / `To Date` selected | Balance columns are calculated as of **To Date**. **Opening Qty** is derived as `Available Qty + Qty Out` for the selected range. |
| `Last Transaction Datetime` is old | The stock position may need a physical count or Stock Reconciliation. |
| `Qty Out` | Period movement total based on `From Date` / `To Date`. `Qty Out` is shown as a positive value and excludes Stock Entries with purpose **Material Transfer**; as-of on-hand is reflected in **Available Qty** / **Stock Value**. |

## 6. Where to Verify

| Check | Where to verify |
| --- | --- |
| Warehouse quantity and value | `Stock Balance` report (set same as-of date) |
| Transaction history | `Stock Ledger` report, filtered by item and warehouse |
| Stock freshness | `Stock Ledger` report → latest posting datetime |
