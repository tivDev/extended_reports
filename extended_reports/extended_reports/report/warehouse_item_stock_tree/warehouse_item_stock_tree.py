import os

import frappe
from frappe.utils import flt, md_to_html
from erpnext.stock.utils import get_stock_balance


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_columns():
	return [
		{
			"label": "Warehouse / Item",
			"fieldname": "label",
			"fieldtype": "Data",
		},
		{
			"label": "Item Code",
			"fieldname": "item_code",
			"fieldtype": "Link",
			"options": "Item",
		},
		{
			"label": "UOM",
			"fieldname": "uom",
			"fieldtype": "Data",
		},
		{
			"label": "Company Stock Qty",
			"fieldname": "company_stock_qty",
			"fieldtype": "Float",
		},
		{
			"label": "Opening Qty",
			"fieldname": "opening_qty",
			"fieldtype": "Float",
		},
		{
			"label": "Opening Amount",
			"fieldname": "opening_amount",
			"fieldtype": "Currency",
		},
		{
			"label": "Available Qty",
			"fieldname": "available_qty",
			"fieldtype": "Float",
		},
		{
			"label": "Qty Out",
			"fieldname": "out_qty",
			"fieldtype": "Float",
		},
		{
			"label": "Amount Out",
			"fieldname": "out_amount",
			"fieldtype": "Currency",
		},
		{
			"label": "Reserved Stock",
			"fieldname": "reserved_stock",
			"fieldtype": "Float",
		},
		{
			"label": "Projected Qty",
			"fieldname": "projected_qty",
			"fieldtype": "Float",
		},
		{
			"label": "Reorder Level",
			"fieldname": "reorder_level",
			"fieldtype": "Float",
		},
		{
			"label": "Last Transaction Datetime",
			"fieldname": "last_transaction_date",
			"fieldtype": "Datetime",
		},
		{
			"label": "Valuation Rate",
			"fieldname": "valuation_rate",
			"fieldtype": "Currency",
		},
		{
			"label": "Stock Value",
			"fieldname": "stock_value",
			"fieldtype": "Currency",
		},
		{
			"label": "Company Stock Value",
			"fieldname": "company_stock_value",
			"fieldtype": "Currency",
		},
		{
			"label": "Warehouse",
			"fieldname": "warehouse",
			"fieldtype": "Link",
			"options": "Warehouse",
			"hidden": 1,
		},
		{
			"label": "Indent",
			"fieldname": "indent",
			"fieldtype": "Int",
			"hidden": 1,
		},
	]


def get_data(filters):
	warehouses = get_warehouses(filters)
	if not warehouses:
		return []

	warehouse_names = [warehouse.name for warehouse in warehouses]
	warehouse_indent = {}
	for warehouse in warehouses:
		warehouse_indent[warehouse.name] = warehouse_indent.get(warehouse.parent_warehouse, -1) + 1

	bins = frappe.get_all(
		"Bin",
		filters={"warehouse": ["in", warehouse_names]},
		fields=["item_code", "warehouse", "projected_qty"],
	)

	item_codes = sorted({row.item_code for row in bins if row.item_code})
	item_details = {}
	if item_codes:
		for item in frappe.get_all(
			"Item",
			filters={"item_code": ["in", item_codes]},
			fields=["name", "stock_uom"],
		):
			item_details[item.name] = item

	company = filters.company or frappe.defaults.get_user_default("Company")
	company_warehouses = get_company_warehouses(company) if company else []
	to_date = filters.get("to_date")
	posting_date = to_date or None
	posting_time = "23:59:59" if to_date else None
	company_stock_by_item = get_company_stock_by_item(
		item_codes, company_warehouses, posting_date=posting_date, posting_time=posting_time
	)
	reserved_by_item_warehouse = get_reserved_stock(item_codes, warehouse_names)
	reorder_by_item_warehouse = get_reorder_levels(item_codes, warehouse_names)
	last_transaction_by_item_warehouse = get_last_transaction_dates(
		item_codes, warehouse_names, to_date=to_date
	)
	movement_by_item_warehouse = get_qty_in_out(
		item_codes, warehouse_names, filters.get("from_date"), filters.get("to_date")
	)

	stock_by_warehouse = {name: 0.0 for name in warehouse_names}
	out_by_warehouse = {name: 0.0 for name in warehouse_names}
	out_amount_by_warehouse = {name: 0.0 for name in warehouse_names}
	available_by_warehouse = {name: 0.0 for name in warehouse_names}
	opening_by_warehouse = {name: 0.0 for name in warehouse_names}
	opening_amount_by_warehouse = {name: 0.0 for name in warehouse_names}
	reserved_by_warehouse = {name: 0.0 for name in warehouse_names}
	projected_by_warehouse = {name: 0.0 for name in warehouse_names}
	items_by_warehouse = {name: [] for name in warehouse_names}

	for bin_row in bins:
		if not bin_row.item_code:
			continue

		qty, rate = get_stock_balance(
			bin_row.item_code,
			bin_row.warehouse,
			posting_date=posting_date,
			posting_time=posting_time,
			with_valuation_rate=True,
		)
		qty = flt(qty)
		rate = flt(rate)

		if not qty and not filters.include_zero_stock:
			continue

		reserved_qty = flt(reserved_by_item_warehouse.get((bin_row.item_code, bin_row.warehouse)))
		projected_qty = flt(bin_row.projected_qty)
		available_qty = qty - reserved_qty
		company_stock = company_stock_by_item.get(bin_row.item_code, frappe._dict())
		company_stock_qty = flt(company_stock.get("qty"))
		company_stock_value = flt(company_stock.get("value"))
		reorder_level = flt(reorder_by_item_warehouse.get((bin_row.item_code, bin_row.warehouse)))
		last_transaction_date = last_transaction_by_item_warehouse.get(
			(bin_row.item_code, bin_row.warehouse)
		)
		stock_value = qty * rate

		movement = movement_by_item_warehouse.get(
			(bin_row.item_code, bin_row.warehouse), frappe._dict()
		)
		out_qty = flt(movement.get("out_qty"))
		out_amount = abs(flt(movement.get("out_amount")))
		opening_qty = available_qty + abs(out_qty)
		opening_amount = stock_value + out_amount

		stock_by_warehouse[bin_row.warehouse] += stock_value
		out_by_warehouse[bin_row.warehouse] += out_qty
		out_amount_by_warehouse[bin_row.warehouse] += out_amount
		available_by_warehouse[bin_row.warehouse] += available_qty
		opening_by_warehouse[bin_row.warehouse] += opening_qty
		opening_amount_by_warehouse[bin_row.warehouse] += opening_amount
		reserved_by_warehouse[bin_row.warehouse] += reserved_qty
		projected_by_warehouse[bin_row.warehouse] += projected_qty
		item = item_details.get(bin_row.item_code, frappe._dict())
		items_by_warehouse[bin_row.warehouse].append(
			{
				"label": bin_row.item_code,
				"row_type": "Item",
				"item_code": bin_row.item_code,
				"uom": item.stock_uom or "",
				"company_stock_qty": company_stock_qty,
				"opening_qty": opening_qty,
				"opening_amount": opening_amount,
				"available_qty": available_qty,
				"out_qty": out_qty,
				"out_amount": -abs(out_amount),
				"reserved_stock": reserved_qty,
				"projected_qty": projected_qty,
				"reorder_level": reorder_level,
				"last_transaction_date": last_transaction_date,
				"valuation_rate": rate,
				"stock_value": stock_value,
				"company_stock_value": company_stock_value,
				"warehouse": bin_row.warehouse,
				"indent": warehouse_indent[bin_row.warehouse] + 1,
			}
		)

	roll_up_totals(warehouses, stock_by_warehouse)
	roll_up_totals(warehouses, out_by_warehouse)
	roll_up_totals(warehouses, out_amount_by_warehouse)
	roll_up_totals(warehouses, available_by_warehouse)
	roll_up_totals(warehouses, opening_by_warehouse)
	roll_up_totals(warehouses, opening_amount_by_warehouse)
	roll_up_totals(warehouses, reserved_by_warehouse)
	roll_up_totals(warehouses, projected_by_warehouse)

	data = []
	for warehouse in warehouses:
		data.append(
			{
				"label": warehouse.name,
				"row_type": "Warehouse",
				"item_code": None,
				"uom": "",
				"company_stock_qty": None,
				"opening_qty": opening_by_warehouse[warehouse.name],
				"opening_amount": opening_amount_by_warehouse[warehouse.name],
				"available_qty": available_by_warehouse[warehouse.name],
				"out_qty": out_by_warehouse[warehouse.name],
				"out_amount": -abs(out_amount_by_warehouse[warehouse.name]),
				"reserved_stock": reserved_by_warehouse[warehouse.name],
				"projected_qty": projected_by_warehouse[warehouse.name],
				"reorder_level": None,
				"last_transaction_date": None,
				"valuation_rate": None,
				"stock_value": stock_by_warehouse[warehouse.name],
				"company_stock_value": None,
				"warehouse": None,
				"indent": warehouse_indent[warehouse.name],
			}
		)
		data.extend(sorted(items_by_warehouse[warehouse.name], key=lambda row: row["label"]))

	return data


def get_warehouses(filters):
	company = filters.company or frappe.defaults.get_user_default("Company")
	if not company:
		return []

	fields = ["name", "parent_warehouse", "lft", "rgt"]

	if filters.warehouse:
		details = frappe.db.get_value(
			"Warehouse",
			filters.warehouse,
			["lft", "rgt"],
			as_dict=True,
		)
		if not details:
			return []
		return frappe.get_all(
			"Warehouse",
			filters={
				"company": company,
				"lft": [">=", details.lft],
				"rgt": ["<=", details.rgt],
			},
			fields=fields,
			order_by="lft",
		)

	return frappe.get_all(
		"Warehouse",
		filters={"company": company},
		fields=fields,
		order_by="lft",
	)


def get_company_warehouses(company):
	return frappe.get_all("Warehouse", filters={"company": company}, pluck="name")


def get_company_stock_by_item(item_codes, warehouses, posting_date=None, posting_time=None):
	stock = {item_code: {"qty": 0.0, "value": 0.0} for item_code in item_codes}
	for item_code in item_codes:
		for warehouse in warehouses:
			qty, rate = get_stock_balance(
				item_code,
				warehouse,
				posting_date=posting_date,
				posting_time=posting_time,
				with_valuation_rate=True,
			)
			qty = flt(qty)
			rate = flt(rate)
			stock[item_code]["qty"] += qty
			stock[item_code]["value"] += qty * rate
	return stock


def get_reserved_stock(item_codes, warehouses):
	from erpnext.stock.doctype.stock_reservation_entry.stock_reservation_entry import (
		get_sre_reserved_qty_for_items_and_warehouses,
	)

	return get_sre_reserved_qty_for_items_and_warehouses(item_codes, warehouses)


def get_reorder_levels(item_codes, warehouses):
	if not item_codes or not warehouses:
		return {}

	rows = frappe.get_all(
		"Item Reorder",
		filters={"parent": ["in", item_codes], "warehouse": ["in", warehouses]},
		fields=["parent", "warehouse", "warehouse_reorder_level"],
	)
	return {(row.parent, row.warehouse): flt(row.warehouse_reorder_level) for row in rows}


def get_last_transaction_dates(item_codes, warehouses, to_date=None):
	if not item_codes or not warehouses:
		return {}

	filters = {"item_code": ["in", item_codes], "warehouse": ["in", warehouses]}
	if to_date:
		filters["posting_date"] = ["<=", to_date]

	rows = frappe.get_all(
		"Stock Ledger Entry",
		filters=filters,
		fields=["item_code", "warehouse", "MAX(posting_datetime) AS last_transaction_date"],
		group_by="item_code, warehouse",
	)
	return {(row.item_code, row.warehouse): row.last_transaction_date for row in rows}


def get_qty_in_out(item_codes, warehouses, from_date=None, to_date=None):
	if not item_codes or not warehouses:
		return {}
	conditions = "sle.item_code in %(item_codes)s and sle.warehouse in %(warehouses)s"
	values = {"item_codes": item_codes, "warehouses": warehouses}
	if from_date:
		conditions += " and sle.posting_date >= %(from_date)s"
		values["from_date"] = from_date
	if to_date:
		conditions += " and sle.posting_date <= %(to_date)s"
		values["to_date"] = to_date
	rows = frappe.db.sql(
		f"""
		select sle.item_code, sle.warehouse,
			sum(
				case
					when sle.actual_qty < 0
					and not (
						sle.voucher_type = 'Stock Entry'
						and se.purpose = 'Material Transfer'
					)
					then sle.actual_qty else 0
				end
			) as out_qty,
			sum(
				case
					when sle.actual_qty < 0
					and not (
						sle.voucher_type = 'Stock Entry'
						and se.purpose = 'Material Transfer'
					)
					then sle.stock_value_difference else 0
				end
			) as out_amount
		from `tabStock Ledger Entry` sle
		left join `tabStock Entry` se
			on se.name = sle.voucher_no and sle.voucher_type = 'Stock Entry'
		where {conditions}
		group by sle.item_code, sle.warehouse
		""",
		values,
		as_dict=True,
	)
	return {
		(row.item_code, row.warehouse): frappe._dict(
			{"out_qty": flt(row.out_qty), "out_amount": flt(row.out_amount)}
		)
		for row in rows
	}


def roll_up_totals(warehouses, totals_by_warehouse):
	warehouse_by_name = {warehouse.name: warehouse for warehouse in warehouses}
	for warehouse in reversed(warehouses):
		parent = warehouse_by_name.get(warehouse.parent_warehouse)
		if parent:
			totals_by_warehouse[parent.name] += totals_by_warehouse[warehouse.name]


@frappe.whitelist()
def get_guideline():
	guideline_path = os.path.join(os.path.dirname(__file__), "USER_GUIDELINE.md")
	with open(guideline_path, encoding="utf-8") as guideline_file:
		return md_to_html(guideline_file.read())

