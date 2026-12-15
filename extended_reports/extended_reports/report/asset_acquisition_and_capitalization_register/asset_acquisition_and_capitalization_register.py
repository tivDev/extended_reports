import os

import frappe
from frappe import _
from frappe.utils import flt, md_to_html


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_columns():
	return [
		{"fieldname": "asset", "fieldtype": "Link", "options": "Asset", "label": _("Asset"), "width": 150},
		{"fieldname": "asset_name", "fieldtype": "Data", "label": _("Asset Name"), "width": 180},
		{"fieldname": "asset_category", "fieldtype": "Link", "options": "Asset Category", "label": _("Asset Category"), "width": 140},
		{"fieldname": "company", "fieldtype": "Link", "options": "Company", "label": _("Company"), "width": 180},
		{"fieldname": "source_type", "fieldtype": "Data", "label": _("Source Type"), "width": 140},
		{"fieldname": "purchase_invoice", "fieldtype": "Link", "options": "Purchase Invoice", "label": _("Purchase Invoice"), "width": 160},
		{"fieldname": "purchase_receipt", "fieldtype": "Link", "options": "Purchase Receipt", "label": _("Purchase Receipt"), "width": 160},
		{"fieldname": "asset_capitalization", "fieldtype": "Link", "options": "Asset Capitalization", "label": _("Asset Capitalization"), "width": 180},
		{"fieldname": "source_date", "fieldtype": "Date", "label": _("Source Date"), "width": 110},
		{"fieldname": "supplier", "fieldtype": "Link", "options": "Supplier", "label": _("Supplier"), "width": 150},
		{"fieldname": "supplier_name", "fieldtype": "Data", "label": _("Supplier Name"), "width": 160},
		{"fieldname": "source_amount", "fieldtype": "Currency", "label": _("Source Amount"), "width": 130},
		{"fieldname": "gross_purchase_amount", "fieldtype": "Currency", "label": _("Gross Purchase Amount"), "width": 160},
		{"fieldname": "cost_center", "fieldtype": "Link", "options": "Cost Center", "label": _("Cost Center"), "width": 140},
		{"fieldname": "asset_status", "fieldtype": "Data", "label": _("Asset Status"), "width": 110},
	]


def get_data(filters):
	source_type = filters.get("source_type") or "All"
	company = filters.get("company")
	assets = get_assets(filters)
	asset_map = {d.name: d for d in assets}
	if not asset_map:
		return []

	data = []
	if source_type in ("All", "Purchase Invoice"):
		pi_map = get_vouchers("Purchase Invoice", filters)
		for asset in assets:
			pi = pi_map.get(asset.purchase_invoice)
			if not pi:
				continue
			data.append(
				{
					"asset": asset.name,
					"asset_name": asset.asset_name,
					"asset_category": asset.asset_category,
					"company": asset.company,
					"source_type": "Purchase Invoice",
					"purchase_invoice": pi.name,
					"source_date": pi.posting_date,
					"supplier": pi.supplier,
					"supplier_name": pi.supplier_name,
					"source_amount": flt(pi.grand_total),
					"gross_purchase_amount": asset.gross_purchase_amount,
					"cost_center": asset.cost_center,
					"asset_status": asset.status,
				}
			)

	if source_type in ("All", "Purchase Receipt"):
		pr_map = get_vouchers("Purchase Receipt", filters)
		for asset in assets:
			pr = pr_map.get(asset.purchase_receipt)
			if not pr:
				continue
			data.append(
				{
					"asset": asset.name,
					"asset_name": asset.asset_name,
					"asset_category": asset.asset_category,
					"company": asset.company,
					"source_type": "Purchase Receipt",
					"purchase_receipt": pr.name,
					"source_date": pr.posting_date,
					"supplier": pr.supplier,
					"supplier_name": pr.supplier_name,
					"source_amount": asset.gross_purchase_amount,
					"gross_purchase_amount": asset.gross_purchase_amount,
					"cost_center": asset.cost_center,
					"asset_status": asset.status,
				}
			)

	if source_type in ("All", "Asset Capitalization"):
		capitalizations = get_capitalizations(filters, list(asset_map))
		for cap in capitalizations:
			asset = asset_map.get(cap.target_asset)
			data.append(
				{
					"asset": cap.target_asset,
					"asset_name": cap.target_asset_name or asset.asset_name,
					"asset_category": asset.asset_category,
					"company": cap.company or asset.company,
					"source_type": "Asset Capitalization",
					"asset_capitalization": cap.name,
					"source_date": cap.posting_date,
					"source_amount": flt(cap.total_value),
					"gross_purchase_amount": asset.gross_purchase_amount,
					"cost_center": cap.cost_center or asset.cost_center,
					"asset_status": asset.status,
				}
			)

	return data


def get_assets(filters):
	asset_filters = {"docstatus": 1}
	if filters.get("company"):
		asset_filters["company"] = filters.company
	if filters.get("asset"):
		asset_filters["name"] = filters.asset
	if filters.get("asset_category"):
		asset_filters["asset_category"] = filters.asset_category
	return frappe.get_all(
		"Asset",
		filters=asset_filters,
		fields=[
			"name",
			"asset_name",
			"asset_category",
			"company",
			"status",
			"cost_center",
			"gross_purchase_amount",
			"purchase_invoice",
			"purchase_receipt",
		],
	)


def get_vouchers(doctype, filters):
	voucher_filters = {"docstatus": 1}
	if filters.get("company"):
		voucher_filters["company"] = filters.company
	if filters.get("from_date"):
		voucher_filters["posting_date"] = [">=", filters.from_date]
	if filters.get("to_date"):
		voucher_filters["posting_date"] = ["<=", filters.to_date]
	return {
		d.name: d
		for d in frappe.get_all(
			doctype,
			filters=voucher_filters,
			fields=["name", "supplier", "supplier_name", "posting_date", "grand_total"],
		)
	}


def get_capitalizations(filters, asset_names):
	cap_filters = {"docstatus": 1, "target_asset": ["in", asset_names]}
	if filters.get("company"):
		cap_filters["company"] = filters.company
	if filters.get("from_date"):
		cap_filters["posting_date"] = [">=", filters.from_date]
	if filters.get("to_date"):
		cap_filters["posting_date"] = ["<=", filters.to_date]
	return frappe.get_all(
		"Asset Capitalization",
		filters=cap_filters,
		fields=[
			"name",
			"target_asset",
			"target_asset_name",
			"company",
			"posting_date",
			"total_value",
			"cost_center",
		],
	)


@frappe.whitelist()
def get_guideline():
	guideline_path = os.path.join(os.path.dirname(__file__), "USER_GUIDELINE.md")
	with open(guideline_path, encoding="utf-8") as guideline_file:
		return md_to_html(guideline_file.read())
