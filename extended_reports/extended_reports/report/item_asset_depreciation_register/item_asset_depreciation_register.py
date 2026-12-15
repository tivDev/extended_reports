# Copyright (c) 2026, Extended Reports and contributors
# For license information, please see license.txt

import os
from itertools import chain

import frappe
from frappe import _
from frappe.query_builder.functions import IfNull, Max, Min, Sum
from frappe.utils import add_months, cstr, flt, getdate, md_to_html, nowdate, today

from erpnext.accounts.report.financial_statements import get_fiscal_year_data, validate_fiscal_year
from erpnext.accounts.utils import get_fiscal_year


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_data(filters):
	conditions = get_conditions(filters)

	assets_linked_to_fb = get_assets_linked_to_fb(filters)

	company_fb = frappe.get_cached_value("Company", filters.company, "default_finance_book")
	if filters.get("include_default_book_assets") and company_fb:
		finance_book = company_fb
	elif filters.get("finance_book"):
		finance_book = filters.get("finance_book")
	else:
		finance_book = None

	depreciation_amount_map = get_asset_depreciation_amount_map(filters, finance_book)
	revaluation_amount_map = get_asset_value_adjustment_map(filters, finance_book)
	depreciation_schedule_date_map = get_depreciation_schedule_date_map(filters, finance_book)

	fields = [
		"name as asset_id",
		"asset_name",
		"item_code",
		"status",
		"department",
		"custodian",
		"company",
		"cost_center",
		"calculate_depreciation",
		"purchase_receipt",
		"asset_category",
		"purchase_date",
		"gross_purchase_amount",
		"total_asset_cost",
		"location",
		"available_for_use_date",
		"purchase_invoice",
		"opening_accumulated_depreciation",
	]

	assets_record = frappe.db.get_all("Asset", filters=conditions, fields=fields, order_by="item_code, name")

	# Resolve item names in one query
	item_codes = list({d.item_code for d in assets_record if d.get("item_code")})
	item_name_map = {}
	if item_codes:
		for row in frappe.get_all("Item", filters={"name": ["in", item_codes]}, fields=["name", "item_name"]):
			item_name_map[row.name] = row.item_name

	# Resolve custodian department in one query
	custodians = list({d.custodian for d in assets_record if d.get("custodian")})
	custodian_department_map = {}
	if custodians:
		for row in frappe.get_all("Employee", filters={"name": ["in", custodians]}, fields=["name", "department"]):
			custodian_department_map[row.name] = row.department

	data = []
	for asset in assets_record:
		if assets_linked_to_fb and asset.calculate_depreciation and asset.asset_id not in assets_linked_to_fb:
			continue

		if not filters.get("include_assets_without_item") and not asset.get("item_code"):
			continue

		depreciation_amount = flt(depreciation_amount_map.get(asset.asset_id))
		revaluation_amount = flt(revaluation_amount_map.get(asset.asset_id))
		schedule_dates = depreciation_schedule_date_map.get(asset.asset_id) or {}
		asset_value = (
			flt(asset.gross_purchase_amount)
			- flt(asset.opening_accumulated_depreciation)
			- depreciation_amount
			+ revaluation_amount
		)

		data.append(
			{
				"item_code": asset.item_code,
				"item_name": item_name_map.get(asset.item_code) or "",
				"asset_id": asset.asset_id,
				"asset_name": asset.asset_name,
				"custodian": asset.custodian,
				"department": custodian_department_map.get(asset.custodian),
				"asset_category": asset.asset_category,
				"status": asset.status,
				"purchase_date": asset.purchase_date,
				"available_for_use_date": asset.available_for_use_date,
				"depreciation_schedule_start_date": schedule_dates.get("depreciation_schedule_start_date"),
				"depreciation_schedule_end_date": schedule_dates.get("depreciation_schedule_end_date"),
				"asset_depreciation_schedule": schedule_dates.get("asset_depreciation_schedule"),
				"gross_purchase_amount": flt(asset.gross_purchase_amount),
				"total_asset_cost": flt(asset.total_asset_cost),
				"opening_accumulated_depreciation": flt(asset.opening_accumulated_depreciation),
				"depreciated_amount": depreciation_amount,
				"asset_value": asset_value,
				"cost_center": asset.cost_center,
				"location": asset.location,
				"company": asset.company,
			}
		)

	return data


def get_conditions(filters):
	conditions = {"docstatus": 1, "calculate_depreciation": 1}
	status = filters.get("status")
	date_field = frappe.scrub(filters.get("date_based_on") or "Purchase Date")

	if filters.get("company"):
		conditions["company"] = filters.company
	if filters.get("item_code"):
		conditions["item_code"] = filters.item_code
	if filters.get("asset"):
		conditions["name"] = filters.asset

	if filters.get("filter_based_on") == "Date Range":
		if not filters.get("from_date") and not filters.get("to_date"):
			filters.from_date = add_months(nowdate(), -12)
			filters.to_date = nowdate()
		conditions[date_field] = ["between", [filters.from_date, filters.to_date]]
	elif filters.get("filter_based_on") == "Fiscal Year":
		if not filters.get("from_fiscal_year") and not filters.get("to_fiscal_year"):
			default_fiscal_year = get_fiscal_year(today())[0]
			filters.from_fiscal_year = default_fiscal_year
			filters.to_fiscal_year = default_fiscal_year

		fiscal_year = get_fiscal_year_data(filters.from_fiscal_year, filters.to_fiscal_year)
		validate_fiscal_year(fiscal_year, filters.from_fiscal_year, filters.to_fiscal_year)
		filters.year_start_date = getdate(fiscal_year.year_start_date)
		filters.year_end_date = getdate(fiscal_year.year_end_date)

		conditions[date_field] = ["between", [filters.year_start_date, filters.year_end_date]]

	if filters.get("only_existing_assets"):
		conditions["is_existing_asset"] = filters.get("only_existing_assets")
	if filters.get("asset_category"):
		conditions["asset_category"] = filters.get("asset_category")
	if filters.get("cost_center"):
		conditions["cost_center"] = filters.get("cost_center")
	if filters.get("department"):
		employee_filters = {"department": filters.department}
		if filters.get("company"):
			employee_filters["company"] = filters.company
		employees = frappe.get_all("Employee", filters=employee_filters, pluck="name")
		if not employees:
			conditions["name"] = "__no_matching_department_asset__"
		else:
			conditions["custodian"] = ["in", employees]

	if status:
		if status == "In Location":
			conditions["status"] = ("not in", ["Sold", "Scrapped", "Capitalized"])
		elif status == "Disposed":
			conditions["status"] = ("in", ["Sold", "Scrapped", "Capitalized"])
		else:
			conditions["status"] = status

	return conditions


def get_assets_linked_to_fb(filters):
	afb = frappe.qb.DocType("Asset Finance Book")
	query = frappe.qb.from_(afb).select(
		afb.parent,
	)

	if filters.get("include_default_book_assets"):
		company_fb = frappe.get_cached_value("Company", filters.company, "default_finance_book")

		if filters.get("finance_book") and cstr(filters.get("finance_book")) != cstr(company_fb):
			frappe.throw(_("To use a different finance book, please uncheck 'Include Default FB Assets'"))

		query = query.where(
			(afb.finance_book.isin([cstr(filters.get("finance_book")), cstr(company_fb), ""])) | (afb.finance_book.isnull())
		)
	else:
		query = query.where(
			(afb.finance_book.isin([cstr(filters.get("finance_book")), ""])) | (afb.finance_book.isnull())
		)

	assets_linked_to_fb = list(chain(*query.run(as_list=1)))

	return assets_linked_to_fb


def get_asset_depreciation_amount_map(filters, finance_book):
	start_date = filters.from_date if filters.filter_based_on == "Date Range" else filters.year_start_date
	end_date = filters.to_date if filters.filter_based_on == "Date Range" else filters.year_end_date

	asset = frappe.qb.DocType("Asset")
	gle = frappe.qb.DocType("GL Entry")
	aca = frappe.qb.DocType("Asset Category Account")
	company = frappe.qb.DocType("Company")

	query = (
		frappe.qb.from_(gle)
		.join(asset)
		.on(gle.against_voucher == asset.name)
		.join(aca)
		.on((aca.parent == asset.asset_category) & (aca.company_name == asset.company))
		.join(company)
		.on(company.name == asset.company)
		.select(asset.name.as_("asset"), Sum(gle.debit).as_("depreciation_amount"))
		.where(gle.account == IfNull(aca.depreciation_expense_account, company.depreciation_expense_account))
		.where(gle.debit != 0)
		.where(gle.is_cancelled == 0)
		.where(company.name == filters.company)
		.where(asset.docstatus == 1)
	)

	if filters.get("only_existing_assets"):
		query = query.where(asset.is_existing_asset == 1)
	if filters.get("asset_category"):
		query = query.where(asset.asset_category == filters.asset_category)
	if filters.get("cost_center"):
		query = query.where(asset.cost_center == filters.cost_center)
	if filters.get("status"):
		if filters.status == "In Location":
			query = query.where(asset.status.notin(["Sold", "Scrapped", "Capitalized"]))
		elif filters.status == "Disposed":
			query = query.where(asset.status.isin(["Sold", "Scrapped", "Capitalized"]))
		else:
			query = query.where(asset.status == filters.status)
	if finance_book:
		query = query.where((gle.finance_book.isin([cstr(finance_book), ""])) | (gle.finance_book.isnull()))
	else:
		query = query.where((gle.finance_book.isin([""])) | (gle.finance_book.isnull()))

	if filters.get("filter_based_on") in ("Date Range", "Fiscal Year"):
		query = query.where(gle.posting_date >= start_date)
		query = query.where(gle.posting_date <= end_date)

	query = query.groupby(asset.name)

	return dict(query.run())


def get_asset_value_adjustment_map(filters, finance_book):
	start_date = filters.from_date if filters.filter_based_on == "Date Range" else filters.year_start_date
	end_date = filters.to_date if filters.filter_based_on == "Date Range" else filters.year_end_date

	asset = frappe.qb.DocType("Asset")
	gle = frappe.qb.DocType("GL Entry")
	aca = frappe.qb.DocType("Asset Category Account")
	company = frappe.qb.DocType("Company")

	query = (
		frappe.qb.from_(gle)
		.join(asset)
		.on(gle.against_voucher == asset.name)
		.join(aca)
		.on((aca.parent == asset.asset_category) & (aca.company_name == asset.company))
		.join(company)
		.on(company.name == asset.company)
		.select(asset.name.as_("asset"), Sum(gle.debit - gle.credit).as_("adjustment_amount"))
		.where(gle.account == aca.fixed_asset_account)
		.where(gle.is_cancelled == 0)
		.where(company.name == filters.company)
		.where(asset.docstatus == 1)
	)

	if filters.get("only_existing_assets"):
		query = query.where(asset.is_existing_asset == 1)
	if filters.get("asset_category"):
		query = query.where(asset.asset_category == filters.asset_category)
	if filters.get("cost_center"):
		query = query.where(asset.cost_center == filters.cost_center)
	if filters.get("status"):
		if filters.status == "In Location":
			query = query.where(asset.status.notin(["Sold", "Scrapped", "Capitalized"]))
		elif filters.status == "Disposed":
			query = query.where(asset.status.isin(["Sold", "Scrapped", "Capitalized"]))
		else:
			query = query.where(asset.status == filters.status)
	if finance_book:
		query = query.where((gle.finance_book.isin([cstr(finance_book), ""])) | (gle.finance_book.isnull()))
	else:
		query = query.where((gle.finance_book.isin([""])) | (gle.finance_book.isnull()))

	if filters.get("filter_based_on") in ("Date Range", "Fiscal Year"):
		query = query.where(gle.posting_date >= start_date)
		query = query.where(gle.posting_date <= end_date)

	query = query.groupby(asset.name)

	return dict(query.run())


def get_depreciation_schedule_date_map(filters, finance_book):
	asset = frappe.qb.DocType("Asset")
	ads = frappe.qb.DocType("Asset Depreciation Schedule")
	ds = frappe.qb.DocType("Depreciation Schedule")

	query = (
		frappe.qb.from_(ads)
		.join(ds)
		.on(ds.parent == ads.name)
		.join(asset)
		.on(asset.name == ads.asset)
		.select(
			ads.asset.as_("asset"),
			Max(ads.name).as_("asset_depreciation_schedule"),
			Min(ds.schedule_date).as_("depreciation_schedule_start_date"),
			Max(ds.schedule_date).as_("depreciation_schedule_end_date"),
		)
		.where(ads.docstatus == 1)
		.where(ads.company == filters.company)
		.where(asset.docstatus == 1)
	)

	if filters.get("only_existing_assets"):
		query = query.where(asset.is_existing_asset == 1)
	if filters.get("asset_category"):
		query = query.where(asset.asset_category == filters.asset_category)
	if filters.get("cost_center"):
		query = query.where(asset.cost_center == filters.cost_center)
	if filters.get("status"):
		if filters.status == "In Location":
			query = query.where(asset.status.notin(["Sold", "Scrapped", "Capitalized"]))
		elif filters.status == "Disposed":
			query = query.where(asset.status.isin(["Sold", "Scrapped", "Capitalized"]))
		else:
			query = query.where(asset.status == filters.status)
	if finance_book:
		query = query.where((ads.finance_book.isin([cstr(finance_book), ""])) | (ads.finance_book.isnull()))
	else:
		query = query.where((ads.finance_book.isin([""])) | (ads.finance_book.isnull()))

	query = query.groupby(ads.asset)

	return {row.asset: row for row in query.run(as_dict=True)}


@frappe.whitelist()
def get_guideline():
	guideline_path = os.path.join(os.path.dirname(__file__), "USER_GUIDELINE.md")
	with open(guideline_path, encoding="utf-8") as guideline_file:
		return md_to_html(guideline_file.read())


def get_columns():
	return [
		{
			"label": _("Item Code"),
			"fieldname": "item_code",
			"fieldtype": "Link",
			"options": "Item",
			"width": 140,
		},
		{
			"label": _("Item Name"),
			"fieldname": "item_name",
			"fieldtype": "Data",
			"width": 180,
		},
		{
			"label": _("Asset"),
			"fieldname": "asset_id",
			"fieldtype": "Link",
			"options": "Asset",
			"width": 120,
		},
		{
			"label": _("Asset Name"),
			"fieldname": "asset_name",
			"fieldtype": "Data",
			"width": 160,
		},
		{
			"label": _("Custodian"),
			"fieldname": "custodian",
			"fieldtype": "Link",
			"options": "Employee",
			"width": 160,
		},
		{
			"label": _("Department"),
			"fieldname": "department",
			"fieldtype": "Link",
			"options": "Department",
			"width": 150,
		},
		{
			"label": _("Asset Category"),
			"fieldname": "asset_category",
			"fieldtype": "Link",
			"options": "Asset Category",
			"width": 140,
		},
		{
			"label": _("Status"),
			"fieldname": "status",
			"fieldtype": "Data",
			"width": 100,
		},
		{
			"label": _("Purchase Date"),
			"fieldname": "purchase_date",
			"fieldtype": "Date",
			"width": 110,
		},
		{
			"label": _("Available For Use Date"),
			"fieldname": "available_for_use_date",
			"fieldtype": "Date",
			"width": 150,
		},
		{
			"label": _("Depreciation Start Date"),
			"fieldname": "depreciation_schedule_start_date",
			"fieldtype": "Date",
			"width": 150,
		},
		{
			"label": _("Depreciation End Date"),
			"fieldname": "depreciation_schedule_end_date",
			"fieldtype": "Date",
			"width": 150,
		},
		{
			"label": _("Asset Depreciation Schedule"),
			"fieldname": "asset_depreciation_schedule",
			"fieldtype": "Link",
			"options": "Asset Depreciation Schedule",
			"width": 220,
		},
		{
			"label": _("Gross Purchase Amount"),
			"fieldname": "gross_purchase_amount",
			"fieldtype": "Currency",
			"options": "Company:company:default_currency",
			"width": 160,
		},
		{
			"label": _("Total Asset Cost"),
			"fieldname": "total_asset_cost",
			"fieldtype": "Currency",
			"options": "Company:company:default_currency",
			"width": 160,
		},
		{
			"label": _("Opening Accumulated Depreciation"),
			"fieldname": "opening_accumulated_depreciation",
			"fieldtype": "Currency",
			"options": "Company:company:default_currency",
			"width": 190,
		},
		{
			"label": _("Depreciated Amount"),
			"fieldname": "depreciated_amount",
			"fieldtype": "Currency",
			"options": "Company:company:default_currency",
			"width": 160,
		},
		{
			"label": _("Asset Value"),
			"fieldname": "asset_value",
			"fieldtype": "Currency",
			"options": "Company:company:default_currency",
			"width": 140,
		},
		{
			"label": _("Cost Center"),
			"fieldname": "cost_center",
			"fieldtype": "Link",
			"options": "Cost Center",
			"width": 140,
		},
		{
			"label": _("Location"),
			"fieldname": "location",
			"fieldtype": "Link",
			"options": "Location",
			"width": 140,
		},
		{
			"label": _("Company"),
			"fieldname": "company",
			"fieldtype": "Link",
			"options": "Company",
			"width": 120,
		},
	]
