Shows DocTypes that have a `company` field and the number of documents for the selected company. Useful before company cleanup or transaction deletion review.

## 1. Purpose

| Item | Description |
| --- | --- |
| Report Type | Frappe Script Report |
| Mode | Read-only; no document is created or changed |
| Main Use | Identify which company-linked DocTypes contain records for a company (especially for cleanup / transaction deletion impact review) |
| Scope | DocTypes with a `company` link field (including Custom Fields), excluding the report’s own internal row dedupe for `Transaction Deletion Record`; single/virtual/excluded DocTypes are hidden by default |
| Totals | `Add Total Row` is not used |

## 2. Filters

| Filter | Required | Meaning |
| --- | --- | --- |
| **Company** | Yes | Company to count documents against (`company` field value). |
| **Only With Documents** | No | Default on. Shows only DocTypes where document count > 0 for the selected company. |
| **Include Excluded DocTypes** | No | Default off. When off, excludes DocTypes that ERPNext ignores for transaction deletion and single/virtual DocTypes. |
| **Module** | No | Limits results to DocTypes in the selected module. |

## 3. Column Guide

| Column | Meaning |
| --- | --- |
| **DocType** | DocType name that contains a `company` link field. |
| **Module** | Module owning the DocType. |
| **Company Field** | The company field name used for counting (normally `company`). |
| **Document Count** | Number of records in that DocType for the selected Company. |
| **Submittable** | Whether the DocType is submittable. |
| **Excluded** | Whether the DocType is in the excluded/single/virtual set (relevant when showing excluded doctypes). |

## 4. Data Sources

| Source | Type | Used for |
| --- | --- | --- |
| `DocField` / `Custom Field` | Metadata | Find DocTypes that have a Link field to `Company` named `company`. |
| ERPNext transaction deletion ignored list | Utility (`get_doctypes_to_be_ignored`) | Identify excluded DocTypes. |
| `DocType` metadata | Metadata | Module, submittable flag, single/virtual exclusion. |
| Target DocType tables | Database count | Document count per DocType for selected company. |

## 5. How to Read the Report

| Situation | What it means / what to do |
| --- | --- |
| High document count | That DocType has company transactions/data; review before company deletion/cleanup. |
| Excluded = Yes (when included) | DocType is normally excluded from deletion flow or is single/virtual; handle with care. |
| Submittable = Yes | Records may have submitted/cancelled lifecycle; review document states before cleanup. |
| No rows | No matching DocTypes with company documents for the selected filters. |

## 6. Where to Verify

| Check | Where to verify |
| --- | --- |
| Document count | List view for the DocType filtered by Company |
| Exclusion logic | ERPNext Transaction Deletion Record behavior / ignored doctypes |
| DocType metadata | DocType form (module, submittable, single/virtual, company field) |
