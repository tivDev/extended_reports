import os

import frappe
from frappe import _
from frappe.utils import md_to_html

from erpnext.setup.doctype.transaction_deletion_record.transaction_deletion_record import (
	get_doctypes_to_be_ignored,
)


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if not filters.company:
		frappe.throw(_("Company is required"))

	return get_columns(), get_data(filters)


def get_columns():
	return [
		{
			"label": _("DocType"),
			"fieldname": "doctype_name",
			"fieldtype": "Link",
			"options": "DocType",
			"width": 220,
		},
		{
			"label": _("Module"),
			"fieldname": "module",
			"fieldtype": "Data",
			"width": 150,
		},
		{
			"label": _("Company Field"),
			"fieldname": "company_field",
			"fieldtype": "Data",
			"width": 120,
		},
		{
			"label": _("Document Count"),
			"fieldname": "document_count",
			"fieldtype": "Int",
			"width": 120,
		},
		{
			"label": _("Submittable"),
			"fieldname": "is_submittable",
			"fieldtype": "Check",
			"width": 100,
		},
		{
			"label": _("Excluded"),
			"fieldname": "is_excluded",
			"fieldtype": "Check",
			"width": 90,
		},
	]


def get_data(filters):
	ignored = set(get_doctypes_to_be_ignored())
	single_or_virtual = set(
		frappe.get_all(
			"DocType",
			or_filters=[["issingle", "=", 1], ["is_virtual", "=", 1]],
			pluck="name",
		)
	)
	excluded = ignored | single_or_virtual

	company_fields = frappe.get_all(
		"DocField",
		filters={"fieldtype": "Link", "options": "Company", "fieldname": "company"},
		fields=["parent as doctype_name", "fieldname as company_field"],
	)
	company_fields.extend(
		frappe.get_all(
			"Custom Field",
			filters={"fieldtype": "Link", "options": "Company", "fieldname": "company"},
			fields=["dt as doctype_name", "fieldname as company_field"],
		)
	)

	seen = set()
	rows = []
	for row in company_fields:
		dt = row.doctype_name
		if not dt or dt in seen or dt == "Transaction Deletion Record":
			continue
		seen.add(dt)

		meta = frappe.get_meta(dt)
		is_excluded = dt in excluded
		if is_excluded and not filters.get("include_excluded_doctypes"):
			continue
		if filters.get("module") and meta.module != filters.module:
			continue
		if not frappe.db.table_exists(dt):
			continue

		count = frappe.db.count(dt, {row.company_field: filters.company})
		if filters.get("only_with_documents") and count == 0:
			continue

		rows.append(
			{
				"doctype_name": dt,
				"module": meta.module,
				"company_field": row.company_field,
				"document_count": count,
				"is_submittable": 1 if meta.is_submittable else 0,
				"is_excluded": 1 if is_excluded else 0,
			}
		)

	rows.sort(key=lambda r: (-r["document_count"], r["doctype_name"]))
	return rows


@frappe.whitelist()
def get_guideline():
	guideline_path = os.path.join(os.path.dirname(__file__), "USER_GUIDELINE.md")
	with open(guideline_path, encoding="utf-8") as guideline_file:
		return md_to_html(guideline_file.read())
