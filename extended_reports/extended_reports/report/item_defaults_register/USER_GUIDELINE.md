# Item Defaults Register — User Guideline

Lists company-specific Item Default settings so you can review default warehouses, suppliers, cost centers, and accounting accounts for Items.

## 1. Purpose

| Item | Description |
| --- | --- |
| Report Type | Frappe Script Report |
| Mode | Read-only; no Item or accounting master data is created or changed |
| Main Use | Review company-specific Item Default settings, including default warehouse, price list, supplier, cost centers, and accounting accounts |
| Scope | `Item Default` child rows for Items matching the selected filters |
| Totals | `Add Total Row` is disabled |

## 2. Filters

| Filter | Required | Meaning |
| --- | --- | --- |
| **Company** | No | Limits Item Default rows to the selected company. Leave blank to see defaults across companies. |
| **Item** | No | Limits to one Item. |
| **Item Group** | No | Limits to Items in the selected Item Group. |
| **Default Warehouse** | No | Limits to Item Default rows with the selected default warehouse. |

## 3. Column Guide

| Column | Meaning |
| --- | --- |
| **Item** | Item code. |
| **Item Name** | Item name from the Item master. |
| **Item Group** | Item Group from the Item master. |
| **Item Status** | `Active` or `Disabled`, derived from `Item.disabled`. |
| **Company** | Company for this Item Default row. |
| **Default Warehouse** | Default warehouse for the item in the company context. |
| **Default Price List** | Default price list configured in Item Defaults. |
| **Default Supplier** | Default supplier configured in Item Defaults. |
| **Buying Cost Center** | Default buying cost center. |
| **Expense Account** | Default expense account. |
| **Provisional Account** | Default provisional account. |
| **Selling Cost Center** | Default selling cost center. |
| **Income Account** | Default income account. |
| **Discount Account** | Default discount account. |
| **Deferred Expense Account** | Default deferred expense account. |
| **Deferred Revenue Account** | Default deferred revenue account. |

## 4. Data Sources

| Source | Type | Used for |
| --- | --- | --- |
| `Item` | DocType | Item name, item group, disabled/status. |
| `Item Default` | DocType (child table rows) | Company-specific defaults: warehouse, price list, supplier, cost centers, and accounts. |

## 5. How to Read the Report

| Situation | What it means / what to do |
| --- | --- |
| Same Item appears multiple times | The Item has defaults configured for multiple companies or multiple Item Default rows. Review the `Company` column. |
| Key account/cost center columns are blank | The default may not be configured at Item Default level; ERPNext may fall back to company/item group/default settings. Verify the effective account resolution before posting transactions. |
| No rows returned | The selected Item may not have Item Default rows matching the filters. Check the Item master’s **Item Defaults** table. |
| Disabled item appears | `Item Status` will show `Disabled`; confirm whether it should still be used in transactions. |

## 6. Where to Verify

| Check | Where to verify |
| --- | --- |
| Item Default configuration | Item form → **Item Defaults** child table |
| Item master status/group | Item form → `Item Group`, `Disabled` |
| Warehouse/company validity | Warehouse, Company, Cost Center, and Account masters |
| Buying transaction behavior | Purchase Invoice / Purchase Receipt → item row default account, cost center, warehouse |
| Selling transaction behavior | Sales Invoice / Delivery Note → item row default income account, cost center, warehouse |