Shows depreciation-expense accounts and the assets/schedule rows under each account, with pending (to-post) depreciation amounts.

## 1. Purpose

| Item | Description |
| --- | --- |
| Report Type | Frappe Script Report (Tree) |
| Mode | Read-only; no Asset, Depreciation Schedule, or Journal Entry is created or changed |
| Main Use | Review depreciation by **Depreciation**-type account, see which assets fall under each account, and identify depreciation schedule amounts pending to post |
| Scope | Submitted Assets with resolved depreciation expense account (`Account.account_type = Depreciation`) and Asset Depreciation Schedule rows matching filters |
| Tree | Level 0 = Account group, Level 1 = Asset group (collapsible), Level 2 = Depreciation Schedule rows |
| Totals | `Add Total Row` is disabled; account/asset rows show grouped pending totals |

## 2. Filters

| Filter | Required | Meaning |
| --- | --- | --- |
| **Company** | Yes | Limits assets, schedules, and depreciation accounts to the selected company. |
| **From Date** | No | Includes schedule rows with `Schedule Date >= From Date`. |
| **To Date** | Yes | Includes schedule rows with `Schedule Date <= To Date` (default: today). |
| **Finance Book** | No | Limits Asset Depreciation Schedules to the selected Finance Book. |
| **Depreciation Account** | No | Limits results to one depreciation expense account (Account Type = Depreciation). |
| **Asset Category** | No | Limits to assets in the selected category. |
| **Item** | No | Limits to assets linked to the selected Item (`Asset.item_code`). |
| **Asset** | No | Limits to one Asset. |
| **Cost Center** | No | Limits to assets in the selected Cost Center. |
| **Include Posted** | No | Off (default): show only pending (not posted) schedule rows. On: also show schedule rows that already have a Journal Entry. |

## 3. Column Guide

| Column | Meaning |
| --- | --- |
| **Account / Asset** | Tree label. Level 0 shows depreciation account (with asset-count badge). Level 1 shows Asset ID (with schedule-row count badge). Level 2 is detail row. |
| **Depreciation Account** | Resolved depreciation expense account for the asset. |
| **Asset** | Asset document. |
| **Asset Name** | Asset name. |
| **Item Code** | Item linked to the asset. |
| **Asset Category** | Asset category. |
| **Schedule Date** | Depreciation Schedule row date. |
| **Pending Amount** | Depreciation amount pending to post (0 for posted rows when Include Posted is enabled). |
| **Accumulated Amount** | Accumulated depreciation amount from the Depreciation Schedule row. |
| **Journal Entry** | Linked Journal Entry for the schedule row, if posted. |
| **Status** | `Pending` = not posted and due on/after today context; `Overdue` = not posted and schedule date is before To Date; `Posted` = Journal Entry exists. |
| **Finance Book** | Finance Book of the Asset Depreciation Schedule. |
| **Cost Center** | Asset cost center. |
| **Company** | Company. |

## 4. Data Sources

| Source | Type | Used for |
| --- | --- | --- |
| `Asset` | DocType | Asset scope (submitted), item/category/cost center/company details. |
| `Asset Category Account` | Child/DocType | Depreciation expense account by asset category + company. |
| `Company` | DocType | Fallback `depreciation_expense_account`. |
| `Account` | DocType | Validate resolved account is `account_type = Depreciation`. |
| `Asset Depreciation Schedule` | DocType | Submitted depreciation schedules per asset/finance book. |
| `Depreciation Schedule` | Child Table | Schedule date, depreciation amount, accumulated amount, journal entry. |

## 5. How to Read the Report

| Situation | What it means / what to do |
| --- | --- |
| Account group row | Shows total pending amount and number of unique assets under that depreciation account. |
| Asset group row | Shows one asset under the account; expand to see schedule rows. |
| Status is **Pending/Overdue** | Schedule row has no Journal Entry; amount is still to be posted (overdue if schedule date is before To Date). |
| Status is **Posted** | Schedule row already has a Journal Entry; shown only when **Include Posted** is enabled. |
| No rows | No matching submitted assets/schedule rows for the selected filters/date range, or resolved accounts are not Depreciation type. |
| Wrong/missing account | Check Asset Category Account depreciation expense account and Company default depreciation expense account. |

## 6. Where to Verify

| Check | Where to verify |
| --- | --- |
| Depreciation account mapping | Asset Category → Accounts (`depreciation_expense_account`) and Company default depreciation expense account |
| Asset details | Asset form → item, category, company, cost center, calculate depreciation |
| Schedule rows | Asset Depreciation Schedule → schedule date, depreciation amount, accumulated amount, journal entry |
| Posted depreciation | Journal Entry linked on Depreciation Schedule row / GL Entry for depreciation account |
| Finance book context | Asset Depreciation Schedule Finance Book and report Finance Book filter |
