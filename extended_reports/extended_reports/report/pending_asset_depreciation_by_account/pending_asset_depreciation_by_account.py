# Copyright (c) 2026, Extended Reports and contributors
# For license information, please see license.txt

import os

import frappe
from frappe import _
from frappe.utils import cstr, flt, getdate, md_to_html, today


def execute(filters=None):
	filters = frappe._dict(filters or {})
	validate_filters(filters)

	if filters.get("view") in ("Account Summary", "Account Summary with Item"):
		columns = get_summary_columns(filters)
		data = get_summary_data(filters)
	else:
		columns = get_columns()
		data = get_data(filters)

	return columns, data


def validate_filters(filters):
	if not filters.get("company"):
		frappe.throw(_("Company is required"))

	if filters.get("from_date"):
		filters.from_date = getdate(filters.from_date)

	if not filters.get("to_date"):
		filters.to_date = today()

	filters.to_date = getdate(filters.to_date)

	if filters.get("from_date") and filters.from_date > filters.to_date:
		frappe.throw(_("From Date cannot be after To Date"))

	if filters.get("view") in ("Account Summary", "Account Summary with Item"):
		if not filters.get("from_date") or not filters.get("to_date"):
			frappe.throw(_("From Date and To Date are required for Account Summary view"))


def get_month_range(from_date, to_date):
	months = []
	current = getdate(from_date).replace(day=1)
	end = getdate(to_date).replace(day=1)
	while current <= end:
		months.append(current)
		if current.month == 12:
			current = current.replace(year=current.year + 1, month=1)
		else:
			current = current.replace(month=current.month + 1)
	return months


def get_month_key(date_obj):
	d = getdate(date_obj)
	return f"m_{d.year}_{d.month:02d}"


def get_month_label(date_obj):
	d = getdate(date_obj)
	return d.strftime("%b %Y")


def get_summary_columns(filters):
	columns = [
		{
			"label": _("Account"),
			"fieldname": "depreciation_account",
			"fieldtype": "Link",
			"options": "Account",
			"width": 280,
		},
	]

	if filters.get("view") == "Account Summary with Item":
		columns.append(
			{
				"label": _("Item"),
				"fieldname": "item_code",
				"fieldtype": "Link",
				"options": "Item",
				"width": 180,
			}
		)

	columns.append(
		{
			"label": _("Total"),
			"fieldname": "total_pending_amount",
			"fieldtype": "Currency",
			"options": "Company:company:default_currency",
			"width": 140,
		}
	)

	for month in get_month_range(filters.from_date, filters.to_date):
		columns.append(
			{
				"label": _(get_month_label(month)),
				"fieldname": get_month_key(month),
				"fieldtype": "Currency",
				"options": "Company:company:default_currency",
				"width": 130,
			}
		)

	columns.append(
		{
			"label": _("Company"),
			"fieldname": "company",
			"fieldtype": "Link",
			"options": "Company",
			"width": 120,
		}
	)

	if filters.get("view") == "Account Summary with Item":
		columns.extend([
			{"label": _("Row ID"), "fieldname": "row_id", "fieldtype": "Data", "hidden": 1, "width": 10},
			{"label": _("Parent Row ID"), "fieldname": "parent_row_id", "fieldtype": "Data", "hidden": 1, "width": 10},
		])

	return columns


def get_summary_data(filters):
	rows = get_pending_schedule_rows(filters)
	grouped = {}
	item_grouped = {}

	for row in rows:
		is_posted = bool(row.journal_entry)
		# Account Summary shows pending amount to pay (not posted)
		if is_posted:
			continue

		account = row.depreciation_account
		amount = flt(row.depreciation_amount)
		month_key = get_month_key(row.schedule_date)
		grouped.setdefault(account, {})
		grouped[account][month_key] = flt(grouped[account].get(month_key)) + amount

		if filters.get("view") == "Account Summary with Item":
			item_code = row.item_code or _("(No Item)")
			item_grouped.setdefault(account, {}).setdefault(item_code, {})
			item_grouped[account][item_code][month_key] = flt(item_grouped[account][item_code].get(month_key)) + amount

	data = []
	months = get_month_range(filters.from_date, filters.to_date)

	for account in sorted(grouped.keys()):
		row = {
			"depreciation_account": account,
			"company": filters.company,
		}
		total = 0.0
		for month in months:
			key = get_month_key(month)
			value = flt(grouped[account].get(key))
			row[key] = value
			total += value
		row["total_pending_amount"] = total

		if filters.get("view") == "Account Summary with Item":
			account_row_id = f"acct::{account}"
			row.update({
				"item_code": "",
				"row_id": account_row_id,
				"parent_row_id": None,
				"indent": 0,
				"is_group": 1,
			})
			data.append(row)

			for item_code in sorted((item_grouped.get(account) or {}).keys()):
				item_row = {
					"depreciation_account": "",
					"item_code": "" if item_code == _("(No Item)") else item_code,
					"company": filters.company,
					"row_id": f"item::{account}::{item_code}",
					"parent_row_id": account_row_id,
					"indent": 1,
					"is_group": 0,
				}
				item_total = 0.0
				for month in months:
					key = get_month_key(month)
					value = flt((item_grouped.get(account) or {}).get(item_code, {}).get(key))
					item_row[key] = value
					item_total += value
				item_row["total_pending_amount"] = item_total
				data.append(item_row)
		else:
			data.append(row)

	return data


def get_columns():
	return [
		{"label": _("Account / Asset"), "fieldname": "account_asset_label", "fieldtype": "Data", "width": 320},
		{"label": _("Depreciation Account"), "fieldname": "depreciation_account", "fieldtype": "Link", "options": "Account", "width": 260},
		{"label": _("Asset"), "fieldname": "asset", "fieldtype": "Link", "options": "Asset", "width": 140},
		{"label": _("Asset Name"), "fieldname": "asset_name", "fieldtype": "Data", "width": 180},
		{"label": _("Custodian"), "fieldname": "custodian", "fieldtype": "Link", "options": "Employee", "width": 160},
		{"label": _("Custodian Department"), "fieldname": "custodian_department", "fieldtype": "Link", "options": "Department", "width": 150},
		{"label": _("Item Code"), "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 140},
		{"label": _("Asset Category"), "fieldname": "asset_category", "fieldtype": "Link", "options": "Asset Category", "width": 140},
		{"label": _("Total Asset Cost"), "fieldname": "total_asset_cost", "fieldtype": "Currency", "options": "Company:company:default_currency", "width": 140},
		{"label": _("Schedule Date"), "fieldname": "schedule_date", "fieldtype": "Date", "width": 110},
		{"label": _("Pending Amount"), "fieldname": "pending_amount", "fieldtype": "Currency", "options": "Company:company:default_currency", "width": 140},
		{"label": _("Accumulated Amount"), "fieldname": "accumulated_amount", "fieldtype": "Currency", "options": "Company:company:default_currency", "width": 160},
		{"label": _("Journal Entry"), "fieldname": "journal_entry", "fieldtype": "Link", "options": "Journal Entry", "width": 160},
		{"label": _("Status"), "fieldname": "posting_status", "fieldtype": "Data", "width": 100},
		{"label": _("Finance Book"), "fieldname": "finance_book", "fieldtype": "Link", "options": "Finance Book", "width": 130},
		{"label": _("Asset Depreciation Schedule"), "fieldname": "asset_depreciation_schedule", "fieldtype": "Link", "options": "Asset Depreciation Schedule", "width": 220},
		{"label": _("Asset Cost Center"), "fieldname": "asset_cost_center", "fieldtype": "Link", "options": "Cost Center", "width": 150},
		{"label": _("Asset Department"), "fieldname": "asset_department", "fieldtype": "Link", "options": "Department", "width": 150},
		{"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 120},
		{"label": _("Row ID"), "fieldname": "row_id", "fieldtype": "Data", "hidden": 1, "width": 10},
		{"label": _("Parent Row ID"), "fieldname": "parent_row_id", "fieldtype": "Data", "hidden": 1, "width": 10},
	]


def get_data(filters):
	schedule_rows = get_pending_schedule_rows(filters)
	grouped = {}

	for row in schedule_rows:
		is_posted = bool(row.journal_entry)
		if is_posted and not filters.get("include_posted"):
			continue

		account = row.depreciation_account
		posting_status = get_posting_status(row.schedule_date, is_posted, filters.to_date)
		amount = flt(row.depreciation_amount)

		grouped.setdefault(account, {}).setdefault(row.asset, []).append(
			frappe._dict(
				{
					"depreciation_account": account,
					"asset": row.asset,
					"asset_name": row.asset_name,
					"custodian": row.custodian,
					"custodian_department": row.custodian_department,
					"item_code": row.item_code,
					"asset_category": row.asset_category,
					"total_asset_cost": flt(row.total_asset_cost),
					"schedule_date": row.schedule_date,
					"pending_amount": 0.0 if is_posted else amount,
					"posted_amount": amount if is_posted else 0.0,
					"accumulated_amount": flt(row.accumulated_depreciation_amount),
					"journal_entry": row.journal_entry,
					"posting_status": posting_status,
					"finance_book": row.finance_book,
					"asset_depreciation_schedule": row.asset_depreciation_schedule,
					"asset_cost_center": row.asset_cost_center,
					"asset_department": row.asset_department,
					"company": row.company,
				}
			)
		)

	data = []
	row_index = 0

	for account in sorted(grouped.keys()):
		asset_rows_map = grouped[account]
		account_rows = [r for rows in asset_rows_map.values() for r in rows]
		total_pending = sum(flt(r.get("pending_amount")) for r in account_rows)
		asset_count = len(asset_rows_map)
		total_asset_cost = sum(flt(rows[0].get("total_asset_cost")) for rows in asset_rows_map.values() if rows)
		account_row_id = f"acct::{account}"

		data.append(
			{
				"row_id": account_row_id,
				"parent_row_id": None,
				"account_asset_label": account,
				"depreciation_account": account,
				"asset_count": asset_count,
				"asset": None,
				"asset_name": "",
				"custodian": None,
				"custodian_department": None,
				"item_code": None,
				"asset_category": None,
				"total_asset_cost": total_asset_cost,
				"schedule_date": None,
				"pending_amount": total_pending,
				"accumulated_amount": None,
				"journal_entry": None,
				"posting_status": "",
				"finance_book": None,
				"asset_cost_center": None,
				"asset_department": None,
				"company": filters.company,
				"indent": 0,
				"is_group": 1,
			}
		)

		for asset_name in sorted(asset_rows_map.keys()):
			rows = sorted(
				asset_rows_map[asset_name],
				key=lambda r: (
					cstr(r.get("schedule_date") or ""),
					cstr(r.get("journal_entry") or ""),
				),
			)
			first = rows[0]
			asset_pending = sum(flt(r.get("pending_amount")) for r in rows)
			asset_row_id = f"asset::{account}::{asset_name}"
			asset_label = first.get("asset") or asset_name

			data.append(
				{
					"row_id": asset_row_id,
					"parent_row_id": account_row_id,
					"account_asset_label": asset_label,
					"depreciation_account": account,
					"asset_count": len(rows),
					"asset": first.get("asset"),
					"asset_name": first.get("asset_name"),
					"custodian": first.get("custodian"),
					"custodian_department": first.get("custodian_department"),
					"item_code": first.get("item_code"),
					"asset_category": first.get("asset_category"),
					"total_asset_cost": flt(first.get("total_asset_cost")),
					"schedule_date": None,
					"pending_amount": asset_pending,
					"accumulated_amount": None,
					"journal_entry": None,
					"posting_status": "",
					"finance_book": first.get("finance_book"),
					"asset_depreciation_schedule": first.get("asset_depreciation_schedule"),
					"asset_cost_center": first.get("asset_cost_center"),
					"asset_department": first.get("asset_department"),
					"company": filters.company,
					"indent": 1,
					"is_group": 1,
				}
			)

			for row in rows:
				row_index += 1
				data.append(
					{
						"row_id": f"sch::{account}::{asset_name}::{row_index}",
						"parent_row_id": asset_row_id,
						"account_asset_label": "",
						"depreciation_account": account,
						"asset": row.get("asset"),
						"asset_name": row.get("asset_name"),
						"custodian": row.get("custodian"),
						"custodian_department": row.get("custodian_department"),
						"item_code": row.get("item_code"),
						"asset_category": row.get("asset_category"),
						"total_asset_cost": None,
						"schedule_date": row.get("schedule_date"),
						"pending_amount": row.get("pending_amount"),
						"accumulated_amount": row.get("accumulated_amount"),
						"journal_entry": row.get("journal_entry"),
						"posting_status": row.get("posting_status"),
						"finance_book": row.get("finance_book"),
						"asset_depreciation_schedule": row.get("asset_depreciation_schedule"),
						"asset_cost_center": row.get("asset_cost_center"),
						"asset_department": row.get("asset_department"),
						"company": row.get("company"),
						"indent": 2,
						"is_group": 0,
					}
				)

	return data


def get_posting_status(schedule_date, is_posted, to_date):
	if is_posted:
		return "Posted"
	if getdate(schedule_date) < getdate(to_date):
		return "Overdue"
	return "Pending"


@frappe.whitelist()
def get_guideline():
	guideline_path = os.path.join(os.path.dirname(__file__), "USER_GUIDELINE.md")
	with open(guideline_path, encoding="utf-8") as guideline_file:
		return md_to_html(guideline_file.read())


def _has_asset_depreciation_schedule_doctype():
	"""v15+ model is usable only when ADS exists AND is the active model."""
	if not frappe.db.table_exists("Asset Depreciation Schedule"):
		return False
	if not frappe.db.exists("DocType", "Asset Depreciation Schedule"):
		return False
	# Guard against orphan/broken ADS record on a v14 codebase (table exists but schema/meta is stale).
	if not frappe.db.has_column("Asset Depreciation Schedule", "company") or not frappe.db.has_column(
		"Asset Depreciation Schedule", "asset"
	):
		return False
	# v14 marker: Asset carries Depreciation Schedule as a child table ("schedules").
	# In a real v15+ setup this child-table model is no longer the active one.
	try:
		asset_meta = frappe.get_meta("Asset")
		has_v14_schedules = any(
			df.fieldtype == "Table" and df.options == "Depreciation Schedule" for df in asset_meta.fields
		)
	except Exception:
		has_v14_schedules = False
	if has_v14_schedules:
		return False
	try:
		frappe.get_meta("Asset Depreciation Schedule")
		return True
	except Exception:
		return False


def get_pending_schedule_rows(filters):
	"""Fetch pending schedule rows using SQL (read-only) for speed."""
	if _has_asset_depreciation_schedule_doctype():
		return _get_pending_rows_v15(filters)
	return _get_pending_rows_v14(filters)


def _build_common_conditions(filters, asset_alias="a", schedule_alias="ds"):
	conditions = [f"{asset_alias}.docstatus = 1", f"{asset_alias}.company = %(company)s"]
	values = {
		"company": filters.company,
		"from_date": filters.get("from_date"),
		"to_date": filters.to_date,
	}

	conditions.append(f"{schedule_alias}.schedule_date <= %(to_date)s")
	if filters.get("from_date"):
		conditions.append(f"{schedule_alias}.schedule_date >= %(from_date)s")

	if filters.get("asset"):
		conditions.append(f"{asset_alias}.name = %(asset)s")
		values["asset"] = filters.asset
	if filters.get("item_code"):
		conditions.append(f"{asset_alias}.item_code = %(item_code)s")
		values["item_code"] = filters.item_code
	if filters.get("asset_category"):
		conditions.append(f"{asset_alias}.asset_category = %(asset_category)s")
		values["asset_category"] = filters.asset_category
	if filters.get("asset_cost_center"):
		conditions.append(f"{asset_alias}.cost_center = %(asset_cost_center)s")
		values["asset_cost_center"] = filters.asset_cost_center
	if filters.get("asset_department"):
		conditions.append(f"{asset_alias}.department = %(asset_department)s")
		values["asset_department"] = filters.asset_department
	if filters.get("custodian_department"):
		conditions.append("emp.department = %(custodian_department)s")
		values["custodian_department"] = filters.custodian_department
	if filters.get("finance_book"):
		conditions.append(f"{schedule_alias}.finance_book = %(finance_book)s")
		values["finance_book"] = filters.finance_book
	if filters.get("depreciation_account"):
		conditions.append("COALESCE(aca.depreciation_expense_account, c.depreciation_expense_account) = %(depreciation_account)s")
		values["depreciation_account"] = filters.depreciation_account
	if filters.get("only_depreciation_account_type"):
		conditions.append("acc.account_type = 'Depreciation'")

	# For detail view include_posted is handled in Python (status/aggregation needs posted rows context?).
	# We keep only non-posted by default; include posted when requested.
	if filters.get("view") == "Account Summary" or not filters.get("include_posted"):
		conditions.append(f"IFNULL({schedule_alias}.journal_entry, '') = ''")

	return " AND ".join(conditions), values


def _get_pending_rows_v14(filters):
	"""v14: Depreciation Schedule is a child table of Asset (parenttype='Asset')."""
	conditions, values = _build_common_conditions(filters, asset_alias="a", schedule_alias="ds")

	query = f"""
		SELECT
			a.name AS asset,
			a.asset_name,
			a.item_code,
			a.asset_category,
			a.company,
			a.cost_center AS asset_cost_center,
			a.department AS asset_department,
			a.custodian,
			emp.department AS custodian_department,
			a.total_asset_cost,
			COALESCE(aca.depreciation_expense_account, c.depreciation_expense_account) AS depreciation_account,
			ds.schedule_date,
			ds.depreciation_amount,
			ds.accumulated_depreciation_amount,
			ds.journal_entry,
			ds.finance_book,
			NULL AS asset_depreciation_schedule
		FROM `tabDepreciation Schedule` ds
		INNER JOIN `tabAsset` a
			ON a.name = ds.parent AND ds.parenttype = 'Asset'
		LEFT JOIN `tabAsset Category Account` aca
			ON aca.parent = a.asset_category AND aca.company_name = %(company)s
		LEFT JOIN `tabCompany` c
			ON c.name = a.company
		LEFT JOIN `tabAccount` acc
			ON acc.name = COALESCE(aca.depreciation_expense_account, c.depreciation_expense_account)
		LEFT JOIN `tabEmployee` emp
			ON emp.name = a.custodian
		WHERE ds.docstatus = 1
			AND {conditions}
			AND COALESCE(aca.depreciation_expense_account, c.depreciation_expense_account) IS NOT NULL
			AND COALESCE(aca.depreciation_expense_account, c.depreciation_expense_account) != ''
		ORDER BY COALESCE(aca.depreciation_expense_account, c.depreciation_expense_account), a.name, ds.schedule_date
	"""

	return frappe.db.sql(query, values, as_dict=True)


def _get_pending_rows_v15(filters):
	"""v15+: Asset Depreciation Schedule is a separate doctype; Depreciation Schedule is its child."""
	conditions, values = _build_common_conditions(filters, asset_alias="a", schedule_alias="ds")

	query = f"""
		SELECT
			a.name AS asset,
			a.asset_name,
			a.item_code,
			a.asset_category,
			a.company,
			a.cost_center AS asset_cost_center,
			a.department AS asset_department,
			a.custodian,
			emp.department AS custodian_department,
			a.total_asset_cost,
			COALESCE(aca.depreciation_expense_account, c.depreciation_expense_account) AS depreciation_account,
			ds.schedule_date,
			ds.depreciation_amount,
			ds.accumulated_depreciation_amount,
			ds.journal_entry,
			ds.finance_book,
			ads.name AS asset_depreciation_schedule
		FROM `tabDepreciation Schedule` ds
		INNER JOIN `tabAsset Depreciation Schedule` ads
			ON ads.name = ds.parent
		INNER JOIN `tabAsset` a
			ON a.name = ads.asset
		LEFT JOIN `tabAsset Category Account` aca
			ON aca.parent = a.asset_category AND aca.company_name = %(company)s
		LEFT JOIN `tabCompany` c
			ON c.name = a.company
		LEFT JOIN `tabAccount` acc
			ON acc.name = COALESCE(aca.depreciation_expense_account, c.depreciation_expense_account)
		LEFT JOIN `tabEmployee` emp
			ON emp.name = a.custodian
		WHERE ads.docstatus = 1
			AND ds.docstatus = 1
			AND {conditions}
			AND COALESCE(aca.depreciation_expense_account, c.depreciation_expense_account) IS NOT NULL
			AND COALESCE(aca.depreciation_expense_account, c.depreciation_expense_account) != ''
		ORDER BY COALESCE(aca.depreciation_expense_account, c.depreciation_expense_account), a.name, ds.schedule_date
	"""

	return frappe.db.sql(query, values, as_dict=True)
