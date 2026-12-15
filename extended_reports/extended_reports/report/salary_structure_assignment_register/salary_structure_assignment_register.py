import os

import frappe
from frappe import _
from frappe.utils import flt, md_to_html


STATUS_MAP = {0: "Draft", 1: "Submitted", 2: "Cancelled"}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_columns():
	return [
		{"fieldname": "assignment", "fieldtype": "Link", "options": "Salary Structure Assignment", "label": _("Assignment"), "width": 160},
		{"fieldname": "status", "fieldtype": "Data", "label": _("Status"), "width": 100},
		{"fieldname": "employee", "fieldtype": "Link", "options": "Employee", "label": _("Employee"), "width": 140},
		{"fieldname": "employee_name", "fieldtype": "Data", "label": _("Employee Name"), "width": 170},
		{"fieldname": "department", "fieldtype": "Link", "options": "Department", "label": _("Department"), "width": 150},
		{"fieldname": "designation", "fieldtype": "Link", "options": "Designation", "label": _("Designation"), "width": 140},
		{"fieldname": "grade", "fieldtype": "Link", "options": "Employee Grade", "label": _("Grade"), "width": 120},
		{"fieldname": "salary_structure", "fieldtype": "Link", "options": "Salary Structure", "label": _("Salary Structure"), "width": 170},
		{"fieldname": "from_date", "fieldtype": "Date", "label": _("From Date"), "width": 110},
		{"fieldname": "company", "fieldtype": "Link", "options": "Company", "label": _("Company"), "width": 180},
		{"fieldname": "currency", "fieldtype": "Link", "options": "Currency", "label": _("Currency"), "width": 100},
		{"fieldname": "base", "fieldtype": "Currency", "label": _("Base"), "width": 130},
		{"fieldname": "variable", "fieldtype": "Currency", "label": _("Variable"), "width": 130},
		{"fieldname": "income_tax_slab", "fieldtype": "Link", "options": "Income Tax Slab", "label": _("Income Tax Slab"), "width": 150},
		{"fieldname": "payroll_payable_account", "fieldtype": "Link", "options": "Account", "label": _("Payroll Payable Account"), "width": 180},
		{"fieldname": "taxable_earnings_till_date", "fieldtype": "Currency", "label": _("Taxable Earnings Till Date"), "width": 170},
		{"fieldname": "tax_deducted_till_date", "fieldtype": "Currency", "label": _("Tax Deducted Till Date"), "width": 160},
		{"fieldname": "leave_encashment_amount_per_day", "fieldtype": "Currency", "label": _("Leave Encashment Per Day"), "width": 170},
	]


def get_data(filters):
	assignment_filters = {}
	for fieldname in ("company", "employee", "department", "currency"):
		if filters.get(fieldname):
			assignment_filters[fieldname] = filters[fieldname]
	if filters.get("from_date"):
		assignment_filters["from_date"] = [">=", filters.from_date]

	assignments = frappe.get_all(
		"Salary Structure Assignment",
		filters=assignment_filters,
		fields=[
			"name",
			"docstatus",
			"employee",
			"employee_name",
			"department",
			"designation",
			"grade",
			"salary_structure",
			"from_date",
			"company",
			"currency",
			"base",
			"variable",
			"income_tax_slab",
			"payroll_payable_account",
			"taxable_earnings_till_date",
			"tax_deducted_till_date",
			"leave_encashment_amount_per_day",
		],
		order_by="from_date desc, name desc",
	)

	data = []
	for assignment in assignments:
		data.append(
			{
				"assignment": assignment.name,
				"status": STATUS_MAP.get(assignment.docstatus, _("Unknown")),
				"employee": assignment.employee,
				"employee_name": assignment.employee_name,
				"department": assignment.department,
				"designation": assignment.designation,
				"grade": assignment.grade,
				"salary_structure": assignment.salary_structure,
				"from_date": assignment.from_date,
				"company": assignment.company,
				"currency": assignment.currency,
				"base": flt(assignment.base),
				"variable": flt(assignment.variable),
				"income_tax_slab": assignment.income_tax_slab,
				"payroll_payable_account": assignment.payroll_payable_account,
				"taxable_earnings_till_date": flt(assignment.taxable_earnings_till_date),
				"tax_deducted_till_date": flt(assignment.tax_deducted_till_date),
				"leave_encashment_amount_per_day": flt(assignment.leave_encashment_amount_per_day),
			}
		)
	return data


@frappe.whitelist()
def get_guideline():
	guideline_path = os.path.join(os.path.dirname(__file__), "USER_GUIDELINE.md")
	with open(guideline_path, encoding="utf-8") as guideline_file:
		return md_to_html(guideline_file.read())
