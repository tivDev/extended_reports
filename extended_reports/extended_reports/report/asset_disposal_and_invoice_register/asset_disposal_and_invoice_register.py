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
		{"fieldname": "sales_invoice", "fieldtype": "Link", "options": "Sales Invoice", "label": _("Sales Invoice"), "width": 160},
		{"fieldname": "customer", "fieldtype": "Link", "options": "Customer", "label": _("Customer"), "width": 160},
		{"fieldname": "customer_name", "fieldtype": "Data", "label": _("Customer Name"), "width": 160},
		{"fieldname": "posting_date", "fieldtype": "Date", "label": _("Posting Date"), "width": 110},
		{"fieldname": "disposal_date", "fieldtype": "Date", "label": _("Disposal Date"), "width": 110},
		{"fieldname": "item_code", "fieldtype": "Link", "options": "Item", "label": _("Item Code"), "width": 150},
		{"fieldname": "qty", "fieldtype": "Float", "label": _("Qty"), "width": 80},
		{"fieldname": "rate", "fieldtype": "Currency", "label": _("Sale Rate"), "width": 120},
		{"fieldname": "sale_amount", "fieldtype": "Currency", "label": _("Sale Amount"), "width": 120},
		{"fieldname": "net_book_value", "fieldtype": "Currency", "label": _("Net Book Value"), "width": 130},
		{"fieldname": "gain_loss", "fieldtype": "Currency", "label": _("Gain / Loss"), "width": 120},
		{"fieldname": "disposal_account", "fieldtype": "Link", "options": "Account", "label": _("Disposal Account"), "width": 180},
		{"fieldname": "asset_status", "fieldtype": "Data", "label": _("Asset Status"), "width": 110},
		{"fieldname": "company", "fieldtype": "Link", "options": "Company", "label": _("Company"), "width": 180},
	]


def get_data(filters):
	si_filters = {"docstatus": 1, "is_return": 0}
	if filters.get("company"):
		si_filters["company"] = filters.company
	if filters.get("from_date"):
		si_filters["posting_date"] = [">=", filters.from_date]
	if filters.get("to_date"):
		si_filters["posting_date"] = ["<=", filters.to_date]
	if filters.get("customer"):
		si_filters["customer"] = filters.customer

	sales_invoices = frappe.get_all(
		"Sales Invoice",
		filters=si_filters,
		fields=["name", "customer", "customer_name", "posting_date", "company"],
	)
	if not sales_invoices:
		return []

	si_map = {d.name: d for d in sales_invoices}
	item_rows = frappe.get_all(
		"Sales Invoice Item",
		filters={"parent": ["in", list(si_map)], "asset": ["is", "set"]},
		fields=["parent as sales_invoice", "asset", "item_code", "qty", "rate", "amount", "income_account"],
	)
	if not item_rows:
		return []

	asset_filters = {"name": ["in", list({d.asset for d in item_rows})]}
	if filters.get("asset"):
		asset_filters["name"] = filters.asset
	if filters.get("asset_category"):
		asset_filters["asset_category"] = filters.asset_category

	assets = frappe.get_all(
		"Asset",
		filters=asset_filters,
		fields=[
			"name",
			"asset_name",
			"asset_category",
			"company",
			"status",
			"disposal_date",
			"gross_purchase_amount",
			"opening_accumulated_depreciation",
			"value_after_depreciation",
		],
	)
	asset_map = {d.name: d for d in assets}

	data = []
	for item in item_rows:
		asset = asset_map.get(item.asset)
		si = si_map.get(item.sales_invoice)
		if not asset or not si:
			continue

		net_book_value = flt(asset.value_after_depreciation) or (
			flt(asset.gross_purchase_amount) - flt(asset.opening_accumulated_depreciation)
		)
		sale_amount = flt(item.amount)
		data.append(
			{
				"asset": asset.name,
				"asset_name": asset.asset_name,
				"asset_category": asset.asset_category,
				"sales_invoice": si.name,
				"customer": si.customer,
				"customer_name": si.customer_name,
				"posting_date": si.posting_date,
				"disposal_date": asset.disposal_date,
				"item_code": item.item_code,
				"qty": item.qty,
				"rate": item.rate,
				"sale_amount": sale_amount,
				"net_book_value": net_book_value,
				"gain_loss": sale_amount - net_book_value,
				"disposal_account": item.income_account,
				"asset_status": asset.status,
				"company": si.company,
			}
		)

	return data


@frappe.whitelist()
def get_guideline():
	guideline_path = os.path.join(os.path.dirname(__file__), "USER_GUIDELINE.md")
	with open(guideline_path, encoding="utf-8") as guideline_file:
		return md_to_html(guideline_file.read())
