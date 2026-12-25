# Copyright (c) 2026, Ditech and contributors
# For license information, please see license.txt

import os

import frappe
from frappe import _
from frappe.utils import flt, md_to_html

from hrms.hr.doctype.leave_application.leave_application import get_leave_details


LEAVE_TYPE = "AL"


def execute(filters=None):
	filters = frappe._dict(filters or {})
	validate_filters(filters)

	columns = get_columns()
	data = get_data(filters)
	return columns, data


def validate_filters(filters):
	if not filters.get("company"):
		frappe.throw(_("Company is required"))
	if not filters.get("date"):
		frappe.throw(_("As Of Date is required"))

	divisor_days = get_divisor_days(filters)
	if divisor_days <= 0:
		frappe.throw(_("Divisor Days must be greater than 0"))

	filters.divisor_days_value = divisor_days


def get_divisor_days(filters):
	divisor = (filters.get("divisor_days") or "30").strip()
	if divisor == "Other":
		return flt(filters.get("custom_days"))
	return flt(divisor)


def get_columns():
	return [
		{
			"label": _("Department"),
			"fieldname": "department",
			"fieldtype": "Link",
			"options": "Department",
			"width": 180,
		},
		{
			"label": _("Employee"),
			"fieldname": "employee",
			"fieldtype": "Link",
			"options": "Employee",
			"width": 140,
		},
		{
			"label": _("Employee Name"),
			"fieldname": "employee_name",
			"fieldtype": "Data",
			"width": 180,
		},
		{
			"label": _("Designation"),
			"fieldname": "designation",
			"fieldtype": "Link",
			"options": "Designation",
			"width": 160,
		},
		{
			"label": _("Leave Type"),
			"fieldname": "leave_type",
			"fieldtype": "Link",
			"options": "Leave Type",
			"width": 100,
		},
		{
			"label": _("Remaining AL"),
			"fieldname": "remaining_leaves",
			"fieldtype": "Float",
			"width": 130,
		},
		{
			"label": _("Base Salary"),
			"fieldname": "base",
			"fieldtype": "Currency",
			"options": "currency",
			"width": 140,
		},
		{
			"label": _("Divisor Days"),
			"fieldname": "divisor_days",
			"fieldtype": "Float",
			"width": 110,
		},
		{
			"label": _("Daily Rate"),
			"fieldname": "daily_rate",
			"fieldtype": "Currency",
			"options": "currency",
			"width": 130,
		},
		{
			"label": _("Payment Need To Pay"),
			"fieldname": "payment_need_to_pay",
			"fieldtype": "Currency",
			"options": "currency",
			"width": 160,
		},
		{
			"label": _("Currency"),
			"fieldname": "currency",
			"fieldtype": "Link",
			"options": "Currency",
			"hidden": 1,
			"width": 90,
		},
		{
			"label": _("Row ID"),
			"fieldname": "row_id",
			"fieldtype": "Data",
			"hidden": 1,
			"width": 1,
		},
		{
			"label": _("Parent Row"),
			"fieldname": "parent_row",
			"fieldtype": "Data",
			"hidden": 1,
			"width": 1,
		},
	]


def _to_list(value):
	if not value:
		return []
	if isinstance(value, str):
		try:
			parsed = frappe.parse_json(value)
		except Exception:
			parsed = value
		value = parsed
	if isinstance(value, (list, tuple, set)):
		return [v for v in value if v]
	return [value]


def get_conditions(filters):
	conditions = {"company": filters.company}
	if filters.get("employee_status"):
		conditions["status"] = filters.get("employee_status")

	departments = _to_list(filters.get("department"))
	if departments:
		conditions["department"] = ["in", departments]

	employees = _to_list(filters.get("employee"))
	if employees:
		conditions["name"] = ["in", employees]

	return conditions


def get_data(filters):
	conditions = get_conditions(filters)
	employees = frappe.get_list(
		"Employee",
		filters=conditions,
		fields=["name", "employee_name", "department", "designation", "company"],
		order_by="department asc, employee_name asc",
	)

	if not employees:
		return []

	base_map = get_latest_base_map([emp.name for emp in employees], filters.company)
	currency = frappe.get_cached_value("Company", filters.company, "default_currency")
	divisor_days = flt(filters.divisor_days_value)
	view = (filters.get("view") or "Details").strip()
	remaining_al_filter = (filters.get("remaining_al_filter") or "All").strip()

	grouped = {}
	for employee in employees:
		department = employee.department or _("(No Department)")
		grouped.setdefault(department, []).append(employee)

	rows = []
	for department in sorted(grouped.keys()):
		dept_employees = grouped[department]
		dept_row_id = f"DEPT::{department}"

		dept_total_remaining = 0.0
		dept_total_payment = 0.0
		employee_rows = []

		for employee in dept_employees:
			leave_details = get_leave_details(employee.name, filters.date)
			allocation = (leave_details.get("leave_allocation") or {}).get(LEAVE_TYPE) or {}

			remaining_leaves = flt(allocation.get("remaining_leaves"))

			if remaining_al_filter == "Has Remaining AL" and remaining_leaves <= 0:
				continue
			if remaining_al_filter == "No Remaining AL" and remaining_leaves > 0:
				continue

			base = flt(base_map.get(employee.name))
			daily_rate = (base / divisor_days) if divisor_days else 0
			payment_need_to_pay = remaining_leaves * daily_rate

			dept_total_remaining += remaining_leaves
			dept_total_payment += payment_need_to_pay

			employee_rows.append(
				{
					"row_id": employee.name,
					"parent_row": dept_row_id,
					"indent": 1,
					"department": employee.department,
					"employee": employee.name,
					"employee_name": employee.employee_name,
					"designation": employee.designation,
					"leave_type": LEAVE_TYPE,
					"remaining_leaves": remaining_leaves,
					"base": base,
					"divisor_days": divisor_days,
					"daily_rate": daily_rate,
					"payment_need_to_pay": payment_need_to_pay,
					"currency": currency,
				}
			)

		if not employee_rows:
			continue

		rows.append(
			{
				"row_id": dept_row_id,
				"parent_row": None,
				"indent": 0,
				"is_group": 1,
				"department": None if department == _("(No Department)") else department,
				"employee": None,
				"employee_name": department,
				"designation": None,
				"leave_type": LEAVE_TYPE,
				"remaining_leaves": dept_total_remaining,
				"base": None,
				"divisor_days": divisor_days,
				"daily_rate": None,
				"payment_need_to_pay": dept_total_payment,
				"currency": currency,
			}
		)

		if view != "Summary":
			rows.extend(employee_rows)

	return rows


def get_latest_base_map(employee_names, company):
	if not employee_names:
		return {}

	rows = frappe.get_all(
		"Salary Structure Assignment",
		filters={
			"employee": ["in", employee_names],
			"docstatus": 1,
			"company": company,
		},
		fields=["employee", "base", "from_date"],
		order_by="employee asc, from_date desc, modified desc",
	)

	base_map = {}
	for row in rows:
		# first row per employee is the latest because of ordering
		if row.employee not in base_map:
			base_map[row.employee] = flt(row.base)

	return base_map


@frappe.whitelist()
def get_guideline():
	guideline_path = os.path.join(os.path.dirname(__file__), "USER_GUIDELINE.md")
	with open(guideline_path, encoding="utf-8") as guideline_file:
		return md_to_html(guideline_file.read())
