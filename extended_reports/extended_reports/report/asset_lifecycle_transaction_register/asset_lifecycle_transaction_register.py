import os

import frappe
from frappe import _
from frappe.utils import flt, md_to_html


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_columns():
	return [
		{"fieldname": "date", "fieldtype": "Date", "label": _("Date"), "width": 110},
		{"fieldname": "asset", "fieldtype": "Link", "options": "Asset", "label": _("Asset"), "width": 150},
		{"fieldname": "asset_name", "fieldtype": "Data", "label": _("Asset Name"), "width": 180},
		{"fieldname": "transaction_type", "fieldtype": "Data", "label": _("Transaction Type"), "width": 140},
		{"fieldname": "document_type", "fieldtype": "Data", "hidden": 1, "label": _("Document Type"), "width": 140},
		{"fieldname": "document", "fieldtype": "Dynamic Link", "options": "document_type", "label": _("Document"), "width": 160},
		{"fieldname": "description", "fieldtype": "Data", "label": _("Description"), "width": 220},
		{"fieldname": "from_location", "fieldtype": "Link", "options": "Location", "label": _("From Location"), "width": 150},
		{"fieldname": "to_location", "fieldtype": "Link", "options": "Location", "label": _("To Location"), "width": 150},
		{"fieldname": "from_employee", "fieldtype": "Link", "options": "Employee", "label": _("From Employee"), "width": 130},
		{"fieldname": "to_employee", "fieldtype": "Link", "options": "Employee", "label": _("To Employee"), "width": 130},
		{"fieldname": "amount", "fieldtype": "Currency", "label": _("Amount"), "width": 130},
		{"fieldname": "user", "fieldtype": "Link", "options": "User", "label": _("User"), "width": 160},
		{"fieldname": "company", "fieldtype": "Link", "options": "Company", "label": _("Company"), "width": 180},
	]


def get_data(filters):
	asset_map = get_assets(filters)
	if not asset_map:
		return []

	transaction_type = filters.get("transaction_type") or "All"
	data = []

	if transaction_type in ("All", "Movement"):
		data += get_movements(filters, asset_map)
	if transaction_type in ("All", "Repair"):
		data += get_repairs(filters, asset_map)
	if transaction_type in ("All", "Value Adjustment"):
		data += get_value_adjustments(filters, asset_map)
	if transaction_type in ("All", "Capitalization"):
		data += get_capitalizations(filters, asset_map)
	if transaction_type in ("All", "Sale"):
		data += get_sales(filters, asset_map)
	if transaction_type == "Activity" or (transaction_type == "All" and filters.get("include_activity")):
		data += get_activities(filters, asset_map)

	return sorted(data, key=lambda row: (str(row.get("date") or ""), row.get("document") or ""))


def get_assets(filters):
	asset_filters = {"docstatus": 1}
	if filters.get("company"):
		asset_filters["company"] = filters.company
	if filters.get("asset"):
		asset_filters["name"] = filters.asset
	if filters.get("asset_category"):
		asset_filters["asset_category"] = filters.asset_category
	return {
		d.name: d
		for d in frappe.get_all(
			"Asset",
			filters=asset_filters,
			fields=["name", "asset_name", "asset_category", "company"],
		)
	}


def base_filters(filters, date_field, company=True):
	result = []
	if company and filters.get("company"):
		result.append(["company", "=", filters.company])
	if filters.get("from_date"):
		result.append([date_field, ">=", filters.from_date])
	if filters.get("to_date"):
		result.append([date_field, "<=", filters.to_date])
	return result


def make_row(asset_map, asset, date, transaction_type, document_type, document, **kwargs):
	asset_doc = asset_map.get(asset)
	if not asset_doc:
		return None
	row = {
		"date": date,
		"asset": asset,
		"asset_name": asset_doc.asset_name,
		"transaction_type": transaction_type,
		"document_type": document_type,
		"document": document,
		"company": asset_doc.company,
	}
	row.update(kwargs)
	return row


def get_movements(filters, asset_map):
	movements = frappe.get_all(
		"Asset Movement",
		filters=[["docstatus", "=", 1], *base_filters(filters, "transaction_date")],
		fields=["name", "purpose", "transaction_date"],
	)
	if not movements:
		return []
	move_map = {d.name: d for d in movements}
	items = frappe.get_all(
		"Asset Movement Item",
		filters={"parent": ["in", list(move_map)]},
		fields=[
			"parent",
			"asset",
			"source_location",
			"target_location",
			"from_employee",
			"to_employee",
		],
	)
	data = []
	for item in items:
		move = move_map.get(item.parent)
		row = make_row(
			asset_map,
			item.asset,
			move.transaction_date,
			"Movement",
			"Asset Movement",
			move.name,
			description=move.purpose,
			from_location=item.source_location,
			to_location=item.target_location,
			from_employee=item.from_employee,
			to_employee=item.to_employee,
		)
		if row:
			data.append(row)
	return data


def get_repairs(filters, asset_map):
	repairs = frappe.get_all(
		"Asset Repair",
		filters=[["docstatus", "=", 1], *base_filters(filters, "completion_date")],
		fields=[
			"name",
			"asset",
			"failure_date",
			"completion_date",
			"repair_cost",
			"total_repair_cost",
			"capitalize_repair_cost",
			"repair_status",
		],
	)
	data = []
	for repair in repairs:
		description = "Capitalized" if repair.capitalize_repair_cost else "Expensed"
		row = make_row(
			asset_map,
			repair.asset,
			repair.completion_date or repair.failure_date,
			"Repair",
			"Asset Repair",
			repair.name,
			description=f"{repair.repair_status} / {description}",
			amount=flt(repair.total_repair_cost) or flt(repair.repair_cost),
		)
		if row:
			data.append(row)
	return data


def get_value_adjustments(filters, asset_map):
	adjustments = frappe.get_all(
		"Asset Value Adjustment",
		filters=[["docstatus", "=", 1], *base_filters(filters, "date")],
		fields=["name", "asset", "date", "difference_amount", "difference_account", "new_asset_value"],
	)
	data = []
	for adjustment in adjustments:
		row = make_row(
			asset_map,
			adjustment.asset,
			adjustment.date,
			"Value Adjustment",
			"Asset Value Adjustment",
			adjustment.name,
			description=f"{adjustment.difference_account} / new value {flt(adjustment.new_asset_value):,.2f}",
			amount=flt(adjustment.difference_amount),
		)
		if row:
			data.append(row)
	return data


def get_capitalizations(filters, asset_map):
	capitalizations = frappe.get_all(
		"Asset Capitalization",
		filters=[["docstatus", "=", 1], *base_filters(filters, "posting_date")],
		fields=["name", "target_asset", "posting_date", "total_value", "cost_center"],
	)
	data = []
	for cap in capitalizations:
		row = make_row(
			asset_map,
			cap.target_asset,
			cap.posting_date,
			"Capitalization",
			"Asset Capitalization",
			cap.name,
			description=f"Target asset capitalized / {cap.cost_center or ''}",
			amount=flt(cap.total_value),
		)
		if row:
			data.append(row)
	return data


def get_sales(filters, asset_map):
	sales_invoices = frappe.get_all(
		"Sales Invoice",
		filters=[["docstatus", "=", 1], ["is_return", "=", 0], *base_filters(filters, "posting_date")],
		fields=["name", "posting_date", "customer"],
	)
	if not sales_invoices:
		return []
	si_map = {d.name: d for d in sales_invoices}
	items = frappe.get_all(
		"Sales Invoice Item",
		filters={"parent": ["in", list(si_map)], "asset": ["is", "set"]},
		fields=["parent", "asset", "amount", "item_code"],
	)
	data = []
	for item in items:
		si = si_map.get(item.parent)
		row = make_row(
			asset_map,
			item.asset,
			si.posting_date,
			"Sale",
			"Sales Invoice",
			si.name,
			description=f"Sold to {si.customer}",
			amount=flt(item.amount),
		)
		if row:
			data.append(row)
	return data


def get_activities(filters, asset_map):
	activities = frappe.get_all(
		"Asset Activity",
		filters=base_filters(filters, "date", company=False),
		fields=["name", "asset", "date", "subject", "user"],
	)
	data = []
	for activity in activities:
		row = make_row(
			asset_map,
			activity.asset,
			activity.date,
			"Activity",
			"Asset Activity",
			activity.name,
			description=activity.subject,
			user=activity.user,
		)
		if row:
			data.append(row)
	return data


@frappe.whitelist()
def get_guideline():
	guideline_path = os.path.join(os.path.dirname(__file__), "USER_GUIDELINE.md")
	with open(guideline_path, encoding="utf-8") as guideline_file:
		return md_to_html(guideline_file.read())
