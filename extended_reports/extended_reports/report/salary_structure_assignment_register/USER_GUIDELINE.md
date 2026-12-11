# Salary Structure Assignment Register — User Guideline

Shows Salary Structure Assignment records with employee, compensation, tax, and payroll account details for review and audit.

## 1. Purpose

| Item | Description |
| --- | --- |
| Report Type | Frappe Script Report |
| Mode | Read-only; no Salary Structure Assignment is created or changed |
| Main Use | Review Salary Structure Assignments, including employee, structure, compensation amounts, tax slab, and payroll-related accounting/tax fields |
| Scope | Salary Structure Assignment records matching selected filters; includes Draft, Submitted, and Cancelled documents |
| Totals | `Add Total Row` is disabled |

## 2. Filters

| Filter | Required | Meaning |
| --- | --- | --- |
| **Company** | No | Limits assignments to the selected company. |
| **Employee** | No | Limits to one Employee. |
| **Department** | No | Limits to assignments in the selected Department. |
| **From Date** | No | Includes assignments with `from_date >=` the selected date. |
| **Currency** | No | Limits to assignments in the selected currency. |

## 3. Column Guide

| Column | Meaning |
| --- | --- |
| **Assignment** | Salary Structure Assignment document name. |
| **Status** | Derived from `docstatus`: `Draft` (0), `Submitted` (1), `Cancelled` (2). |
| **Employee** | Employee linked to the assignment. |
| **Employee Name** | Employee full name. |
| **Department** | Employee department on the assignment. |
| **Designation** | Employee designation on the assignment. |
| **Grade** | Employee grade on the assignment. |
| **Salary Structure** | Assigned Salary Structure. |
| **From Date** | Effective start date of the assignment. |
| **Company** | Company for the assignment. |
| **Currency** | Assignment currency. |
| **Base** | Base salary amount. |
| **Variable** | Variable salary amount. |
| **Income Tax Slab** | Linked Income Tax Slab, if configured. |
| **Payroll Payable Account** | Payroll payable account used for payroll processing. |
| **Taxable Earnings Till Date** | Taxable earnings accumulated till date on the assignment. |
| **Tax Deducted Till Date** | Tax deducted accumulated till date on the assignment. |
| **Leave Encashment Per Day** | Leave encashment amount per day configured on the assignment. |

## 4. Data Sources

| Source | Type | Used for |
| --- | --- | --- |
| `Salary Structure Assignment` | DocType | All assignment fields shown in the report, including status/docstatus, employee details, compensation, tax, and payroll account fields. |

## 5. How to Read the Report

| Situation | What it means / what to do |
| --- | --- |
| Status is **Draft** | Assignment exists but is not submitted; payroll should not rely on it until submitted and valid. |
| Status is **Cancelled** | Assignment was cancelled; keep for audit/history but do not treat as active compensation. |
| Multiple assignments for same employee | Review `From Date` and `Status` to determine the effective assignment for payroll periods. |
| Base/Variable is zero | Confirm the assignment values and salary structure components; some setups may use structure-only or variable-specific configurations. |
| Tax/payroll fields are blank | The assignment may not have those optional fields configured; verify Income Tax Slab and Payroll Payable Account as needed. |

## 6. Where to Verify

| Check | Where to verify |
| --- | --- |
| Assignment details and status | Salary Structure Assignment form → status, employee, from date, salary structure, base/variable |
| Employee master details | Employee form → department, designation, grade, company |
| Salary structure configuration | Salary Structure form → earnings/deductions, company, currency, payroll settings |
| Payroll processing impact | Salary Slip / Payroll Entry for the employee and period |
| Tax configuration | Income Tax Slab and employee tax-related payroll records |