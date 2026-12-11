import os

import frappe
from frappe import _
from frappe.utils import flt, getdate, md_to_html


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_columns():
	return [
		{"fieldname": "asset", "fieldtype": "Link", "options": "Asset", "label": _("Asset"), "width": 150},
		{"fieldname": "asset_name", "fieldtype": "Data", "label": _("Asset Name"), "width": 180},
		{"fieldname": "asset_category", "fieldtype": "Link", "options": "Asset Category", "label": _("Asset Category"), "width": 140},
		{"fieldname": "company", "fieldtype": "Link", "options": "Company", "label": _("Company"), "width": 180},
		{"fieldname": "asset_status", "fieldtype": "Data", "label": _("Asset Status"), "width": 110},
		{"fieldname": "asset_purchase_invoice", "fieldtype": "Link", "options": "Purchase Invoice", "label": _("Asset Purchase Invoice"), "width": 160},
		{"fieldname": "asset_pi_total", "fieldtype": "Currency", "label": _("Asset PI Total"), "width": 130},
		{"fieldname": "gross_purchase_amount", "fieldtype": "Currency", "label": _("Gross Purchase Amount"), "width": 160},
		{"fieldname": "repair", "fieldtype": "Link", "options": "Asset Repair", "label": _("Asset Repair"), "width": 160},
		{"fieldname": "failure_date", "fieldtype": "Datetime", "label": _("Failure Date"), "width": 150},
		{"fieldname": "completion_date", "fieldtype": "Datetime", "label": _("Completion Date"), "width": 150},
		{"fieldname": "repair_status", "fieldtype": "Data", "label": _("Repair Status"), "width": 110},
		{"fieldname": "repair_cost", "fieldtype": "Currency", "label": _("Repair Cost"), "width": 120},
		{"fieldname": "total_repair_cost", "fieldtype": "Currency", "label": _("Total Repair Cost"), "width": 140},
		{"fieldname": "repair_count", "fieldtype": "Int", "label": _("Repairs"), "width": 80},
		{"fieldname": "asset_total_repair_cost", "fieldtype": "Currency", "label": _("Asset Total Repair Cost"), "width": 170},
		{"fieldname": "repair_purchase_invoice", "fieldtype": "Link", "options": "Purchase Invoice", "label": _("Repair Purchase Invoice"), "width": 160},
		{"fieldname": "repair_pi_total", "fieldtype": "Currency", "label": _("Repair PI Total"), "width": 130},
		{"fieldname": "asset_total_repair_pi", "fieldtype": "Currency", "label": _("Asset Total Repair PI"), "width": 170},
	]


def get_data(filters):
	repairs = get_repairs(filters)
	if not repairs:
		return []

	asset_map = get_assets(filters, list({repair.asset for repair in repairs}))
	if not asset_map:
		return []

	pi_map = get_purchase_invoices(
		{repair.purchase_invoice for repair in repairs if repair.purchase_invoice}
		| {asset.purchase_invoice for asset in asset_map.values() if asset.purchase_invoice}
	)

	asset_totals = {}
	for repair in repairs:
		if repair.asset not in asset_map:
			continue
		totals = asset_totals.setdefault(
			repair.asset, {"repair_count": 0, "repair_cost": 0.0, "pi": {}}
		)
		totals["repair_count"] += 1
		totals["repair_cost"] += flt(repair.total_repair_cost) or flt(repair.repair_cost)
		if repair.purchase_invoice and repair.purchase_invoice in pi_map:
			totals["pi"][repair.purchase_invoice] = flt(pi_map[repair.purchase_invoice].grand_total)

	data = []
	for repair in repairs:
		asset = asset_map.get(repair.asset)
		if not asset:
			continue

		asset_pi = pi_map.get(asset.purchase_invoice)
		repair_pi = pi_map.get(repair.purchase_invoice)
		totals = asset_totals[repair.asset]

		data.append(
			{
				"asset": asset.name,
				"asset_name": asset.asset_name,
				"asset_category": asset.asset_category,
				"company": asset.company,
				"asset_status": asset.status,
				"asset_purchase_invoice": asset.purchase_invoice,
				"asset_pi_total": flt(asset_pi.grand_total) if asset_pi else 0,
				"gross_purchase_amount": flt(asset.gross_purchase_amount),
				"repair": repair.name,
				"failure_date": repair.failure_date,
				"completion_date": repair.completion_date,
				"repair_status": repair.repair_status,
				"repair_cost": flt(repair.repair_cost),
				"total_repair_cost": flt(repair.total_repair_cost) or flt(repair.repair_cost),
				"repair_count": totals["repair_count"],
				"asset_total_repair_cost": totals["repair_cost"],
				"repair_purchase_invoice": repair.purchase_invoice,
				"repair_pi_total": flt(repair_pi.grand_total) if repair_pi else 0,
				"asset_total_repair_pi": sum(totals["pi"].values()),
			}
		)

	return sorted(
		data, key=lambda row: (row["asset"], str(row["completion_date"] or ""), row["repair"])
	)


def get_repairs(filters):
	repair_filters = {"docstatus": 1}
	if filters.get("company"):
		repair_filters["company"] = filters.company
	if filters.get("asset"):
		repair_filters["asset"] = filters.asset
	if filters.get("repair_status"):
		repair_filters["repair_status"] = filters.repair_status

	repairs = frappe.get_all(
		"Asset Repair",
		filters=repair_filters,
		fields=[
			"name",
			"asset",
			"asset_name",
			"company",
			"failure_date",
			"completion_date",
			"repair_status",
			"repair_cost",
			"total_repair_cost",
			"purchase_invoice",
		],
	)

	from_date = getdate(filters.from_date) if filters.get("from_date") else None
	to_date = getdate(filters.to_date) if filters.get("to_date") else None
	if not from_date and not to_date:
		return repairs

	result = []
	for repair in repairs:
		repair_date_value = repair.completion_date or repair.failure_date
		if not repair_date_value:
			continue
		repair_date = getdate(repair_date_value)
		if from_date and repair_date < from_date:
			continue
		if to_date and repair_date > to_date:
			continue
		result.append(repair)
	return result


def get_assets(filters, asset_names):
	asset_filters = {"name": ["in", asset_names]}
	if filters.get("company"):
		asset_filters["company"] = filters.company
	if filters.get("asset_category"):
		asset_filters["asset_category"] = filters.asset_category
	return {
		asset.name: asset
		for asset in frappe.get_all(
			"Asset",
			filters=asset_filters,
			fields=[
				"name",
				"asset_name",
				"asset_category",
				"company",
				"status",
				"gross_purchase_amount",
				"purchase_invoice",
			],
		)
	}


def get_purchase_invoices(invoice_names):
	if not invoice_names:
		return {}
	return {
		invoice.name: invoice
		for invoice in frappe.get_all(
			"Purchase Invoice",
			filters={"name": ["in", list(invoice_names)], "docstatus": 1},
			fields=["name", "grand_total", "posting_date", "supplier"],
		)
	}


@frappe.whitelist()
def get_guideline():
	guideline_path = os.path.join(os.path.dirname(__file__), "USER_GUIDELINE.md")
	with open(guideline_path, encoding="utf-8") as guideline_file:
		return md_to_html(guideline_file.read())
