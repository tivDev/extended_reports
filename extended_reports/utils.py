import frappe


@frappe.whitelist(allow_guest=True)
def get_stock_balance(item_code="STL-RB16", warehouse="Central Yard - ACCL", posting_date="2026-12-02"):
	return {
		"actual_qty": get_opening_stock_balance(item_code, warehouse, posting_date),
		"qty_out": get_qty_out(item_code, warehouse, posting_date),
	}


def get_opening_stock_balance(item_code, warehouse, posting_date):
	"""
	Get the opening stock balance for a given item and warehouse on a specific posting date.
	"""
	# Get the opening stock balance using Frappe's built-in methods
	opening_balance = frappe.db.get_value(
		"Bin",
		{"item_code": item_code, "warehouse": warehouse},
		"actual_qty",
	)

	# If no opening balance is found, return 0
	if opening_balance is None:
		return 0

	return opening_balance


def get_qty_out(item_code, warehouse, posting_date=None):
	"""
	Get total outgoing quantity for an item and warehouse from Stock Ledger Entry.
	"""
	conditions = [
		"item_code = %(item_code)s",
		"warehouse = %(warehouse)s",
		"is_cancelled = 0",
		"actual_qty < 0",
	]
	values = {
		"item_code": item_code,
		"warehouse": warehouse,
	}

	if posting_date:
		conditions.append("posting_date <= %(posting_date)s")
		values["posting_date"] = posting_date

	qty_out = frappe.db.sql(
		f"""
		SELECT ABS(COALESCE(SUM(actual_qty), 0)) as qty_out
		FROM `tabStock Ledger Entry`
		WHERE {" AND ".join(conditions)}
		""",
		values,
		as_dict=True,
	)

	return qty_out[0].qty_out or 0
