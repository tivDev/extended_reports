Shows depreciable assets (item-wise) with purchase/depreciation values and depreciation schedule start/end dates.

## 1. Purpose

| Item | Description |
| --- | --- |
| Report Type | Frappe Script Report |
| Mode | Read-only; no Asset, GL Entry, or Depreciation Schedule is created or changed |
| Main Use | Review depreciable assets by item/asset, including gross value, opening accumulated depreciation, depreciated amount, current asset value, and depreciation schedule date range |
| Scope | Submitted Assets where `Calculate Depreciation` is enabled, matching selected filters |
| Totals | `Add Total Row` is disabled |

## 2. Filters

| Filter | Required | Meaning |
| --- | --- | --- |
| **Company** | Yes | Limits assets and GL/depreciation data to the selected company. |
| **Status** | No | Asset status filter (default: In Location). `In Location` excludes Sold/Scrapped/Capitalized; `Disposed` includes Sold/Scrapped/Capitalized. |
| **Item** | No | Limits to assets linked to the selected Item. |
| **Asset** | No | Limits to one Asset. |
| **Asset Category** | No | Limits to one Asset Category. |
| **Cost Center** | No | Limits to one Cost Center. |
| **Only Existing Assets** | No | Shows only assets marked as existing assets. |
| **Include Assets Without Item** | No | Default off. When off, assets without `item_code` are excluded. |
| **Finance Book** | No | Finance Book used for depreciation/value adjustment calculations. |
| **Include Default FB Assets** | No | Default on. Includes default finance book assets (and blank finance book entries where applicable) per report logic. |
| **Period Based On** | Yes | `Fiscal Year` or `Date Range` (default: Fiscal Year). |
| **Start/End Date** | When Date Range | Date range used for the selected date basis. |
| **Start/End Year** | When Fiscal Year | Fiscal year range used for the selected date basis. |
| **Date Based On** | Yes | `Purchase Date` or `Available For Use Date` for period filtering of assets. |

## 3. Column Guide

| Column | Meaning |
| --- | --- |
| **Item Code** | Item linked to the asset. |
| **Item Name** | Item name. |
| **Asset** | Asset document. |
| **Asset Name** | Asset name. |
| **Asset Category** | Asset category. |
| **Status** | Current asset status (shown as indicator pill). |
| **Purchase Date** | Asset purchase date. |
| **Available For Use Date** | Date asset became available for use. |
| **Depreciation Start Date** | First schedule date from submitted Asset Depreciation Schedule (finance-book-aware). |
| **Depreciation End Date** | Last schedule date from submitted Asset Depreciation Schedule (finance-book-aware). |
| **Gross Purchase Amount** | Gross purchase amount of the asset. |
| **Opening Accumulated Depreciation** | Opening accumulated depreciation on the asset. |
| **Depreciated Amount** | Depreciation amount from GL Entries (depreciation expense account) in the selected period/filters. |
| **Asset Value** | `Gross Purchase Amount - Opening Accumulated Depreciation - Depreciated Amount + Revaluation/Adjustment Amount`. |
| **Cost Center** | Asset cost center. |
| **Location** | Asset location. |
| **Company** | Company. |

## 4. Data Sources

| Source | Type | Used for |
| --- | --- | --- |
| `Asset` | DocType | Asset master fields, status, values, dates, item/category/location/cost center. |
| `Asset Finance Book` | Child/DocType | Finance-book linkage for depreciation-book filtering logic. |
| `GL Entry` | DocType | Depreciated amount and value adjustment amount. |
| `Asset Category Account` / `Company` | DocType | Depreciation expense/fixed asset account resolution for GL mapping. |
| `Asset Depreciation Schedule` / `Depreciation Schedule` | DocType / Child Table | Depreciation schedule start/end dates (min/max schedule date). |
| `Item` | DocType | Item name. |

## 5. How to Read the Report

| Situation | What it means / what to do |
| --- | --- |
| Status is **Partially/Fully Depreciated** | Depreciation has progressed; verify accumulated/depreciated values against schedules and GL. |
| Depreciation Start/End Date is blank | No submitted Asset Depreciation Schedule rows found for the asset in the applicable finance-book context. |
| Depreciated Amount is 0 | No matching depreciation GL entries in the selected period/filter context (or not posted yet). |
| Asset Value looks unexpected | Check opening accumulated depreciation, period filters, finance book selection, and revaluation/adjustment GL entries. |
| Asset missing | Confirm it is submitted, has Calculate Depreciation enabled, and matches filters (including Include Assets Without Item). |

## 6. Where to Verify

| Check | Where to verify |
| --- | --- |
| Asset master values | Asset form → purchase amount, opening accumulated depreciation, status, finance books |
| Depreciation schedule dates | Asset Depreciation Schedule (submitted) → schedule rows |
| Depreciated amount | GL Entries for depreciation expense account against the asset |
| Asset value adjustments | GL Entries affecting fixed asset account/value adjustments |
| Item details | Item form (`item_code`, item name) |
