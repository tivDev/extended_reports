import os

import frappe
from frappe import _
from frappe.utils import md_to_html


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_columns():
	return [
		{"fieldname": "item", "fieldtype": "Link", "options": "Item", "label": _("Item"), "width": 150},
		{"fieldname": "item_name", "fieldtype": "Data", "label": _("Item Name"), "width": 180},
		{"fieldname": "item_group", "fieldtype": "Link", "options": "Item Group", "label": _("Item Group"), "width": 140},
		{"fieldname": "item_status", "fieldtype": "Data", "label": _("Item Status"), "width": 110},
		{"fieldname": "company", "fieldtype": "Link", "options": "Company", "label": _("Company"), "width": 180},
		{"fieldname": "default_warehouse", "fieldtype": "Link", "options": "Warehouse", "label": _("Default Warehouse"), "width": 160},
		{"fieldname": "default_price_list", "fieldtype": "Link", "options": "Price List", "label": _("Default Price List"), "width": 150},
		{"fieldname": "default_supplier", "fieldtype": "Link", "options": "Supplier", "label": _("Default Supplier"), "width": 150},
		{"fieldname": "buying_cost_center", "fieldtype": "Link", "options": "Cost Center", "label": _("Buying Cost Center"), "width": 160},
		{"fieldname": "expense_account", "fieldtype": "Link", "options": "Account", "label": _("Expense Account"), "width": 180},
		{"fieldname": "default_provisional_account", "fieldtype": "Link", "options": "Account", "label": _("Provisional Account"), "width": 170},
		{"fieldname": "selling_cost_center", "fieldtype": "Link", "options": "Cost Center", "label": _("Selling Cost Center"), "width": 160},
		{"fieldname": "income_account", "fieldtype": "Link", "options": "Account", "label": _("Income Account"), "width": 180},
		{"fieldname": "default_discount_account", "fieldtype": "Link", "options": "Account", "label": _("Discount Account"), "width": 170},
		{"fieldname": "deferred_expense_account", "fieldtype": "Link", "options": "Account", "label": _("Deferred Expense Account"), "width": 180},
		{"fieldname": "deferred_revenue_account", "fieldtype": "Link", "options": "Account", "label": _("Deferred Revenue Account"), "width": 180},
	]


def get_data(filters):
	item_map = get_items(filters)
	if not item_map:
		return []

	default_filters = {"parenttype": "Item", "parent": ["in", list(item_map)]}
	if filters.get("company"):
		default_filters["company"] = filters.company
	if filters.get("default_warehouse"):
		default_filters["default_warehouse"] = filters.default_warehouse

	defaults = frappe.get_all(
		"Item Default",
		filters=default_filters,
		fields=[
			"parent",
			"company",
			"default_warehouse",
			"default_price_list",
			"default_supplier",
			"buying_cost_center",
			"expense_account",
			"default_provisional_account",
			"selling_cost_center",
			"income_account",
			"default_discount_account",
			"deferred_expense_account",
			"deferred_revenue_account",
		],
		order_by="parent asc, company asc",
	)

	data = []
	for default in defaults:
		item = item_map.get(default.parent)
		if not item:
			continue
		data.append(
			{
				"item": item.name,
				"item_name": item.item_name,
				"item_group": item.item_group,
				"item_status": _("Disabled") if item.disabled else _("Active"),
				"company": default.company,
				"default_warehouse": default.default_warehouse,
				"default_price_list": default.default_price_list,
				"default_supplier": default.default_supplier,
				"buying_cost_center": default.buying_cost_center,
				"expense_account": default.expense_account,
				"default_provisional_account": default.default_provisional_account,
				"selling_cost_center": default.selling_cost_center,
				"income_account": default.income_account,
				"default_discount_account": default.default_discount_account,
				"deferred_expense_account": default.deferred_expense_account,
				"deferred_revenue_account": default.deferred_revenue_account,
			}
		)
	return data


def get_items(filters):
	item_filters = {}
	if filters.get("item"):
		item_filters["name"] = filters.item
	if filters.get("item_group"):
		item_filters["item_group"] = filters.item_group
	return {
		item.name: item
		for item in frappe.get_all(
			"Item",
			filters=item_filters,
			fields=["name", "item_name", "item_group", "disabled"],
		)
	}


@frappe.whitelist()
def get_guideline():
	guideline_path = os.path.join(os.path.dirname(__file__), "USER_GUIDELINE.md")
	with open(guideline_path, encoding="utf-8") as guideline_file:
		return md_to_html(guideline_file.read())
