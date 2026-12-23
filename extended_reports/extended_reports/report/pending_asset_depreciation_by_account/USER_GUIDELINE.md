Shows depreciation expense accounts and the assets/depreciation schedule rows under each account, with pending (to-post) depreciation amounts.

## 1. Purpose

| Item | Description |
| --- | --- |
| Report Type | Frappe Script Report (Tree in Detail view) |
| Mode | Read-only; no Asset, Depreciation Schedule, or Journal Entry is created or changed |
| Main Use | Review pending depreciation by resolved depreciation expense account, see which assets/schedules contribute, and identify amounts not yet posted |
| Scope | Submitted Assets (`docstatus=1`) in the selected company with a resolved depreciation expense account (Asset Category Account `depreciation_expense_account`, fallback Company `depreciation_expense_account`) and depreciation schedule rows matching filters |
| Version support | Supports ERPNext v14 (Depreciation Schedule child rows on Asset) and v15+ (Asset Depreciation Schedule + Depreciation Schedule rows). The report auto-detects the active model. |
| Views | **Asset & Schedule Detail** (tree: Account > Asset > Schedule rows) and **Account Summary** (monthly pending totals by account) |
| Totals | `Add Total Row` is disabled; group rows show aggregated pending totals |

## 2. Filters

| Filter | Required | Meaning |
| --- | --- | --- |
| **Company** | Yes | Limits assets and schedule rows to the selected company. |
| **View** | Yes | `Asset & Schedule Detail` or `Account Summary`. |
| **From Date** | No (Detail) / Yes (Account Summary) | Start of schedule-date range. In Account Summary, both From Date and To Date are required. |
| **To Date** | Yes | End of schedule-date range (default: today). |
| **Finance Book** | No | Limits schedule rows to the selected Finance Book. |
| **Only Depreciation Account Type** | No | Off (default): include resolved depreciation expense accounts regardless of Account Type. On: include only accounts where `Account.account_type = Depreciation`. |
| **Depreciation Account** | No | Limits results to one resolved depreciation expense account. |
| **Asset Category** | No | Limits to assets in the selected category. |
| **Item** | No | Limits to assets linked to the selected Item (`Asset.item_code`). |
| **Asset** | No | Limits to one Asset. |
| **Asset Cost Center** | No | Limits to assets in the selected Cost Center. |
| **Asset Department** | No | Limits to assets in the selected Department. |
| **Custodian Department** | No | Limits to assets whose custodian employee belongs to the selected Department. |
| **Include Posted** | No | Off (default): show only pending (not posted) schedule rows. On (Detail view): also show posted rows. Account Summary always shows pending/unposted amounts. |

## 3. Column Guide

### Asset & Schedule Detail

| Column | Meaning |
| --- | --- |
| **Account / Asset** | Tree label. Level 0 shows depreciation account (asset-count badge). Level 1 shows Asset ID (row-count badge). Level 2 is a schedule row. |
| **Depreciation Account** | Resolved depreciation expense account for the asset. |
| **Asset / Asset Name** | Asset document and name. |
| **Custodian / Custodian Department** | Asset custodian and custodian's department. |
| **Item Code / Asset Category** | Item and category of the asset. |
| **Total Asset Cost** | Asset total cost. |
| **Schedule Date** | Depreciation schedule row date. |
| **Pending Amount** | Depreciation amount pending to post (0 for posted rows when Include Posted is enabled). |
| **Accumulated Amount** | Accumulated depreciation amount from the schedule row. |
| **Journal Entry** | Linked Journal Entry for the schedule row, if posted. |
| **Status** | `Pending` = not posted and schedule date is on/after To Date; `Overdue` = not posted and schedule date is before To Date; `Posted` = Journal Entry exists. |
| **Finance Book** | Finance Book of the schedule row/schedule. |
| **Asset Depreciation Schedule** | v15+ Asset Depreciation Schedule document (blank on v14). |
| **Asset Cost Center / Asset Department** | Asset cost center and department. |
| **Company** | Company. |

### Account Summary

| Column | Meaning |
| --- | --- |
| **Account** | Resolved depreciation expense account. |
| **Total** | Total pending (unposted) depreciation amount for the selected period. |
| **Month columns** | Pending amount per month in the selected From/To range. |
| **Company** | Company. |

## 4. Data Sources

| Source | Type | Used for |
| --- | --- | --- |
| `Asset` | DocType | Asset scope (submitted), item/category/cost center/department/custodian/company details. |
| `Asset Category Account` | Child/DocType | Depreciation expense account by asset category + company. |
| `Company` | DocType | Fallback `depreciation_expense_account`. |
| `Account` | DocType | Account type check (only when **Only Depreciation Account Type** is enabled). |
| `Asset Depreciation Schedule` | DocType (v15+) | Submitted depreciation schedules per asset/finance book (used when v15+ model is active). |
| `Depreciation Schedule` | Child Table | Schedule date, depreciation amount, accumulated amount, journal entry (child of Asset in v14; child of Asset Depreciation Schedule in v15+). |
| `Employee` | DocType | Custodian department mapping. |

## 5. How to Read the Report

| Situation | What it means / what to do |
| --- | --- |
| Account group row | Shows total pending amount and number of assets under that depreciation account. |
| Asset group row | Shows one asset under the account; expand to see schedule rows. |
| Status is **Pending/Overdue** | Schedule row has no Journal Entry; amount is still to be posted (overdue if schedule date is before To Date). |
| Status is **Posted** | Schedule row already has a Journal Entry; shown only when **Include Posted** is enabled (Detail view). |
| No rows | No matching submitted assets/schedule rows for the selected filters/date range; or no unposted rows in range; or resolved account missing/filtered out. |
| Asset missing from report | Confirm the asset has depreciation schedule rows in the selected From/To period. Assets with no schedule rows in that period (or fully posted outside/inside range as applicable) will not appear. |
| Wrong/missing account | Check Asset Category Account `depreciation_expense_account` and Company default `depreciation_expense_account`. If the account type is not `Depreciation`, leave **Only Depreciation Account Type** unchecked. |

## 6. Where to Verify

| Check | Where to verify |
| --- | --- |
| Depreciation account mapping | Asset Category → Accounts (`depreciation_expense_account`) and Company default depreciation expense account |
| Asset details | Asset form → item, category, company, cost center, department, custodian, calculate depreciation |
| Schedule rows (v14) | Asset form → Depreciation Schedule table (schedule date, depreciation amount, accumulated amount, journal entry) |
| Schedule rows (v15+) | Asset Depreciation Schedule → Depreciation Schedule rows |
| Posted depreciation | Journal Entry linked on Depreciation Schedule row / GL Entry for depreciation account |
| Finance book context | Schedule row / Asset Depreciation Schedule Finance Book and report Finance Book filter |
