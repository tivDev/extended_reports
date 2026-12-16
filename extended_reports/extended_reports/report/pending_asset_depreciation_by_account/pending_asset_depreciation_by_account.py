# Copyright (c) 2026, Extended Reports and contributors
# For license information, please see license.txt

import os

import frappe
from frappe import _
from frappe.utils import cstr, flt, getdate, md_to_html, today


def execute(filters=None):
	filters = frappe._dict(filters or {})
	validate_filters(filters)

	if filters.get("view") == "Account Summary":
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

	if filters.get("view") == "Account Summary":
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
		{
			"label": _("Total"),
			"fieldname": "total_pending_amount",
			"fieldtype": "Currency",
			"options": "Company:company:default_currency",
			"width": 140,
		},
	]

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
	return columns


def get_summary_data(filters):
	assets = get_assets(filters)
	if not assets:
		return []

	account_map = get_depreciation_account_map(filters.company, assets)
	account_type_map = get_account_type_map(list(set(account_map.values())))

	filtered_assets = {}
	for asset in assets:
		account = account_map.get(asset.name)
		if not account:
			continue
		if account_type_map.get(account) != "Depreciation":
			continue
		if filters.get("depreciation_account") and account != filters.get("depreciation_account"):
			continue
		filtered_assets[asset.name] = asset

	if not filtered_assets:
		return []

	schedule_rows = get_schedule_rows(filters, list(filtered_assets.keys()))
	grouped = {}

	for row in schedule_rows:
		asset = filtered_assets.get(row.asset)
		if not asset:
			continue

		account = account_map.get(asset.name)
		if not account:
			continue

		is_posted = bool(row.journal_entry)
		if not filters.get("include_posted") and is_posted:
			continue

		# Account Summary shows pending amount to pay (not posted)
		if is_posted:
			continue

		amount = flt(row.depreciation_amount)
		month_key = get_month_key(row.schedule_date)
		grouped.setdefault(account, {})
		grouped[account][month_key] = flt(grouped[account].get(month_key)) + amount

	data = []
	for account in sorted(grouped.keys()):
		row = {
			"depreciation_account": account,
			"company": filters.company,
		}
		total = 0.0
		for month in get_month_range(filters.from_date, filters.to_date):
			key = get_month_key(month)
			value = flt(grouped[account].get(key))
			row[key] = value
			total += value
		row["total_pending_amount"] = total
		data.append(row)

	return data


def get_columns():
	return [
		{
			"label": _("Account / Asset"),
			"fieldname": "account_asset_label",
			"fieldtype": "Data",
			"width": 320,
		},
		{
			"label": _("Depreciation Account"),
			"fieldname": "depreciation_account",
			"fieldtype": "Link",
			"options": "Account",
			"width": 260,
		},
		{
			"label": _("Asset"),
			"fieldname": "asset",
			"fieldtype": "Link",
			"options": "Asset",
			"width": 140,
		},
		{
			"label": _("Asset Name"),
			"fieldname": "asset_name",
			"fieldtype": "Data",
			"width": 180,
		},
		{
			"label": _("Custodian"),
			"fieldname": "custodian",
			"fieldtype": "Link",
			"options": "Employee",
			"width": 160,
		},
		{
			"label": _("Custodian Department"),
			"fieldname": "custodian_department",
			"fieldtype": "Link",
			"options": "Department",
			"width": 150,
		},
		{
			"label": _("Item Code"),
			"fieldname": "item_code",
			"fieldtype": "Link",
			"options": "Item",
			"width": 140,
		},
		{
			"label": _("Asset Category"),
			"fieldname": "asset_category",
			"fieldtype": "Link",
			"options": "Asset Category",
			"width": 140,
		},
		{
			"label": _("Total Asset Cost"),
			"fieldname": "total_asset_cost",
			"fieldtype": "Currency",
			"options": "Company:company:default_currency",
			"width": 140,
		},
		{
			"label": _("Schedule Date"),
			"fieldname": "schedule_date",
			"fieldtype": "Date",
			"width": 110,
		},
		{
			"label": _("Pending Amount"),
			"fieldname": "pending_amount",
			"fieldtype": "Currency",
			"options": "Company:company:default_currency",
			"width": 140,
		},
		{
			"label": _("Accumulated Amount"),
			"fieldname": "accumulated_amount",
			"fieldtype": "Currency",
			"options": "Company:company:default_currency",
			"width": 160,
		},
		{
			"label": _("Journal Entry"),
			"fieldname": "journal_entry",
			"fieldtype": "Link",
			"options": "Journal Entry",
			"width": 160,
		},
		{
			"label": _("Status"),
			"fieldname": "posting_status",
			"fieldtype": "Data",
			"width": 100,
		},
		{
			"label": _("Finance Book"),
			"fieldname": "finance_book",
			"fieldtype": "Link",
			"options": "Finance Book",
			"width": 130,
		},
		{
			"label": _("Asset Depreciation Schedule"),
			"fieldname": "asset_depreciation_schedule",
			"fieldtype": "Link",
			"options": "Asset Depreciation Schedule",
			"width": 220,
		},
		{
			"label": _("Asset Cost Center"),
			"fieldname": "asset_cost_center",
			"fieldtype": "Link",
			"options": "Cost Center",
			"width": 150,
		},
		{
			"label": _("Asset Department"),
			"fieldname": "asset_department",
			"fieldtype": "Link",
			"options": "Department",
			"width": 150,
		},
		{
			"label": _("Company"),
			"fieldname": "company",
			"fieldtype": "Link",
			"options": "Company",
			"width": 120,
		},
		{
			"label": _("Row ID"),
			"fieldname": "row_id",
			"fieldtype": "Data",
			"hidden": 1,
			"width": 10,
		},
		{
			"label": _("Parent Row ID"),
			"fieldname": "parent_row_id",
			"fieldtype": "Data",
			"hidden": 1,
			"width": 10,
		},
	]


def get_data(filters):
	assets = get_assets(filters)
	if not assets:
		return []

	account_map = get_depreciation_account_map(filters.company, assets)
	account_type_map = get_account_type_map(list(set(account_map.values())))

	custodians = list({d.custodian for d in assets if d.get("custodian")})
	custodian_department_map = {}
	if custodians:
		for row in frappe.get_all("Employee", filters={"name": ["in", custodians]}, fields=["name", "department"]):
			custodian_department_map[row.name] = row.department

	# Keep only assets whose resolved account is a Depreciation account
	filtered_assets = {}
	for asset in assets:
		account = account_map.get(asset.name)
		if not account:
			continue
		if account_type_map.get(account) != "Depreciation":
			continue
		if filters.get("depreciation_account") and account != filters.get("depreciation_account"):
			continue
		filtered_assets[asset.name] = asset

	if not filtered_assets:
		return []

	schedule_rows = get_schedule_rows(filters, list(filtered_assets.keys()))
	grouped = {}

	for row in schedule_rows:
		asset = filtered_assets.get(row.asset)
		if not asset:
			continue

		account = account_map.get(asset.name)
		if not account:
			continue

		is_posted = bool(row.journal_entry)
		if is_posted and not filters.get("include_posted"):
			continue

		posting_status = get_posting_status(row.schedule_date, is_posted, filters.to_date)
		amount = flt(row.depreciation_amount)

		grouped.setdefault(account, {}).setdefault(asset.name, []).append(
			{
				"depreciation_account": account,
				"asset": asset.name,
				"asset_name": asset.asset_name,
				"custodian": asset.custodian,
				"custodian_department": custodian_department_map.get(asset.custodian),
				"item_code": asset.item_code,
				"asset_category": asset.asset_category,
				"total_asset_cost": flt(asset.total_asset_cost),
				"schedule_date": row.schedule_date,
				"pending_amount": 0.0 if is_posted else amount,
				"posted_amount": amount if is_posted else 0.0,
				"accumulated_amount": flt(row.accumulated_depreciation_amount),
				"journal_entry": row.journal_entry,
				"posting_status": posting_status,
				"finance_book": row.finance_book,
				"asset_depreciation_schedule": row.asset_depreciation_schedule,
				"asset_cost_center": asset.cost_center,
				"asset_department": asset.department,
				"company": asset.company,
			}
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


def get_assets(filters):
	conditions = {
		"docstatus": 1,
		"company": filters.company,
	}

	if filters.get("asset"):
		conditions["name"] = filters.asset
	if filters.get("item_code"):
		conditions["item_code"] = filters.item_code
	if filters.get("asset_category"):
		conditions["asset_category"] = filters.asset_category
	if filters.get("asset_cost_center"):
		conditions["cost_center"] = filters.asset_cost_center
	if filters.get("asset_department"):
		conditions["department"] = filters.asset_department
	if filters.get("custodian_department"):
		employee_filters = {"department": filters.custodian_department}
		if filters.get("company"):
			employee_filters["company"] = filters.company
		employees = frappe.get_all("Employee", filters=employee_filters, pluck="name")
		if not employees:
			return []
		conditions["custodian"] = ["in", employees]

	return frappe.get_all(
		"Asset",
		filters=conditions,
		fields=[
			"name",
			"asset_name",
			"item_code",
			"asset_category",
			"company",
			"cost_center",
			"department",
			"custodian",
			"calculate_depreciation",
			"total_asset_cost",
		],
		order_by="asset_category, name",
	)


def get_depreciation_account_map(company, assets):
	company_default_account = frappe.get_cached_value("Company", company, "depreciation_expense_account")
	categories = list({d.asset_category for d in assets if d.get("asset_category")})

	category_account_map = {}
	if categories:
		rows = frappe.get_all(
			"Asset Category Account",
			filters={
				"parent": ["in", categories],
				"company_name": company,
			},
			fields=["parent", "depreciation_expense_account"],
		)
		for row in rows:
			if row.depreciation_expense_account:
				category_account_map[row.parent] = row.depreciation_expense_account

	account_map = {}
	for asset in assets:
		account = category_account_map.get(asset.asset_category) or company_default_account
		if account:
			account_map[asset.name] = account

	return account_map


def get_account_type_map(accounts):
	if not accounts:
		return {}

	rows = frappe.get_all(
		"Account",
		filters={"name": ["in", list(set(accounts))]},
		fields=["name", "account_type"],
	)
	return {row.name: row.account_type for row in rows}


@frappe.whitelist()
def get_guideline():
	guideline_path = os.path.join(os.path.dirname(__file__), "USER_GUIDELINE.md")
	with open(guideline_path, encoding="utf-8") as guideline_file:
		return md_to_html(guideline_file.read())


def _has_asset_depreciation_schedule_doctype():
	"""v15+ model is usable only when ADS exists AND is the active model."""
	table_exists = frappe.db.table_exists("Asset Depreciation Schedule")
	if not table_exists:
		return False

	doctype_exists = frappe.db.exists("DocType", "Asset Depreciation Schedule")
	if not doctype_exists:
		return False

	has_company = frappe.db.has_column("Asset Depreciation Schedule", "company")
	has_asset = frappe.db.has_column("Asset Depreciation Schedule", "asset")
	# Guard against orphan/broken ADS record on a v14 codebase (table exists but schema/meta is stale).
	if not has_company or not has_asset:
		return False

	# v14 marker: Asset carries Depreciation Schedule as a child table ("schedules").
	# In a real v15+ setup this child-table model is no longer the active one.
	try:
		asset_meta = frappe.get_meta("Asset")
		has_v14_schedules = any(
			df.fieldtype == "Table" and df.options == "Depreciation Schedule" for df in asset_meta.fields
		)
	except Exception as e:
		has_v14_schedules = False
	if has_v14_schedules:
		return False

	try:
		frappe.get_meta("Asset Depreciation Schedule")
		return True
	except Exception as e:
		return False


def get_schedule_rows(filters, asset_ids):
	if not asset_ids:
		return []

	use_ads = _has_asset_depreciation_schedule_doctype()
	if use_ads:
		return _get_schedule_rows_from_ads(filters, asset_ids)

	return _get_schedule_rows_from_asset(filters, asset_ids)  # v14


def _get_schedule_rows_from_ads(filters, asset_ids):
	ads_filters = {
		"docstatus": 1,
		"company": filters.company,
		"asset": ["in", asset_ids],
	}
	if filters.get("finance_book"):
		ads_filters["finance_book"] = filters.finance_book

	schedules = frappe.get_all(
		"Asset Depreciation Schedule",
		filters=ads_filters,
		fields=["name", "asset", "finance_book"],
	)
	if not schedules:
		return []

	schedule_map = {d.name: d for d in schedules}

	ds_filters = {
		"parent": ["in", list(schedule_map.keys())],
		"schedule_date": ["<=", filters.to_date],
	}
	if filters.get("from_date"):
		ds_filters["schedule_date"] = ["between", [filters.from_date, filters.to_date]]

	rows = frappe.get_all(
		"Depreciation Schedule",
		filters=ds_filters,
		fields=["parent", "schedule_date", "depreciation_amount", "accumulated_depreciation_amount", "journal_entry"],
		order_by="schedule_date asc",
	)

	result = []
	for row in rows:
		parent = schedule_map.get(row.parent)
		if not parent:
			continue
		result.append(
			frappe._dict(
				{
					"asset": parent.asset,
					"finance_book": parent.finance_book,
					"asset_depreciation_schedule": parent.name,
					"schedule_date": row.schedule_date,
					"depreciation_amount": row.depreciation_amount,
					"accumulated_depreciation_amount": row.accumulated_depreciation_amount,
					"journal_entry": row.journal_entry,
				}
			)
		)

	return result


def _get_schedule_rows_from_asset(filters, asset_ids):
	# v14: Depreciation Schedule is a child table of Asset (parenttype=Asset)
	ds_filters = {
		"parent": ["in", asset_ids],
		"parenttype": "Asset",
		"docstatus": 1,
		"schedule_date": ["<=", filters.to_date],
	}
	if filters.get("from_date"):
		ds_filters["schedule_date"] = ["between", [filters.from_date, filters.to_date]]
	if filters.get("finance_book"):
		ds_filters["finance_book"] = filters.finance_book

	rows = frappe.get_all(
		"Depreciation Schedule",
		filters=ds_filters,
		fields=[
			"parent as asset",
			"finance_book",
			"schedule_date",
			"depreciation_amount",
			"accumulated_depreciation_amount",
			"journal_entry",
		],
		order_by="schedule_date asc",
	)

	return [
		frappe._dict(
			{
				"asset": row.asset,
				"finance_book": row.finance_book,
				"asset_depreciation_schedule": None,  # no ADS doctype in v14
				"schedule_date": row.schedule_date,
				"depreciation_amount": row.depreciation_amount,
				"accumulated_depreciation_amount": row.accumulated_depreciation_amount,
				"journal_entry": row.journal_entry,
			}
		)
		for row in rows
	]