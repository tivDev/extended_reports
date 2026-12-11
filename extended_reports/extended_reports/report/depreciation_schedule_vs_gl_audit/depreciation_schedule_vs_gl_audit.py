import os

import frappe
from frappe import _
from frappe.query_builder.functions import Sum
from frappe.utils import flt, getdate, md_to_html


def execute(filters=None):
	filters = frappe._dict(filters or {})
	data = get_data(filters)
	return get_columns(), data


def get_columns():
	return [
		{"fieldname": "asset", "fieldtype": "Link", "options": "Asset", "label": _("Asset"), "width": 150},
		{"fieldname": "asset_name", "fieldtype": "Data", "label": _("Asset Name"), "width": 180},
		{"fieldname": "asset_category", "fieldtype": "Link", "options": "Asset Category", "label": _("Asset Category"), "width": 140},
		{"fieldname": "company", "fieldtype": "Link", "options": "Company", "label": _("Company"), "width": 180},
		{"fieldname": "finance_book", "fieldtype": "Link", "options": "Finance Book", "label": _("Finance Book"), "width": 150},
		{"fieldname": "schedule_date", "fieldtype": "Date", "label": _("Schedule Date"), "width": 110},
		{"fieldname": "scheduled_amount", "fieldtype": "Currency", "label": _("Scheduled Amount"), "width": 140},
		{"fieldname": "journal_entry", "fieldtype": "Link", "options": "Journal Entry", "label": _("Journal Entry"), "width": 160},
		{"fieldname": "gl_amount", "fieldtype": "Currency", "label": _("GL Amount"), "width": 120},
		{"fieldname": "variance", "fieldtype": "Currency", "label": _("Variance"), "width": 120},
		{"fieldname": "posting_status", "fieldtype": "Data", "label": _("Posting Status"), "width": 120},
	]


def get_data(filters):
	parent_filters = {"docstatus": ["<", 2], "status": "Active"}
	if filters.get("company"):
		parent_filters["company"] = filters.company
	if filters.get("asset"):
		parent_filters["asset"] = filters.asset
	if filters.get("finance_book"):
		parent_filters["finance_book"] = filters.finance_book

	parents = frappe.get_all(
		"Asset Depreciation Schedule",
		filters=parent_filters,
		fields=["name", "asset", "finance_book", "company"],
	)
	if not parents:
		return []

	parent_map = {d.name: d for d in parents}
	schedule_filters = {"parent": ["in", list(parent_map)]}
	if filters.get("from_date"):
		schedule_filters["schedule_date"] = [">=", filters.from_date]
	if filters.get("to_date"):
		schedule_filters["schedule_date"] = ["<=", filters.to_date]

	schedule_rows = frappe.get_all(
		"Depreciation Schedule",
		filters=schedule_filters,
		fields=["parent", "idx", "schedule_date", "depreciation_amount", "journal_entry"],
		order_by="parent, idx",
	)
	if not schedule_rows:
		return []

	asset_map = {
		d.name: d
		for d in frappe.get_all(
			"Asset",
			filters={"name": ["in", list({d.asset for d in parents})]},
			fields=["name", "asset_name", "asset_category"],
		)
	}
	gl_map = get_gl_amounts(list({d.journal_entry for d in schedule_rows if d.journal_entry}))

	data = []
	for row in schedule_rows:
		parent = parent_map.get(row.parent)
		if not parent:
			continue
		asset = asset_map.get(parent.asset)
		if not asset:
			continue
		if filters.get("asset_category") and asset.asset_category != filters.asset_category:
			continue

		journal_entry = row.journal_entry
		gl_amount = flt(gl_map.get((journal_entry, parent.asset))) if journal_entry else 0.0
		scheduled_amount = flt(row.depreciation_amount)
		variance = scheduled_amount - gl_amount if journal_entry else 0.0

		if not journal_entry:
			posting_status = "Overdue" if getdate(row.schedule_date) < getdate() else "Pending"
		elif abs(variance) > 0.01:
			posting_status = "Mismatch"
		else:
			posting_status = "Posted"

		if filters.get("posting_status") and filters.posting_status != posting_status:
			continue

		data.append(
			{
				"asset": parent.asset,
				"asset_name": asset.asset_name,
				"asset_category": asset.asset_category,
				"company": parent.company,
				"finance_book": parent.finance_book,
				"schedule_date": row.schedule_date,
				"scheduled_amount": scheduled_amount,
				"journal_entry": journal_entry,
				"gl_amount": gl_amount,
				"variance": variance,
				"posting_status": posting_status,
			}
		)

	return data


def get_gl_amounts(journal_entries):
	if not journal_entries:
		return {}

	gle = frappe.qb.DocType("GL Entry")
	account = frappe.qb.DocType("Account")
	rows = (
		frappe.qb.from_(gle)
		.join(account)
		.on(gle.account == account.name)
		.select(
			gle.voucher_no,
			gle.against_voucher,
			(Sum(gle.debit_in_account_currency) - Sum(gle.credit_in_account_currency)).as_("gl_amount"),
		)
		.where(
			(gle.voucher_type == "Journal Entry")
			& (gle.voucher_no.isin(journal_entries))
			& (gle.against_voucher_type == "Asset")
			& (account.account_type == "Depreciation")
			& (gle.is_cancelled == 0)
		)
		.groupby(gle.voucher_no, gle.against_voucher)
		.run(as_dict=True)
	)
	return {(r.voucher_no, r.against_voucher): flt(r.gl_amount) for r in rows}


@frappe.whitelist()
def get_guideline():
	guideline_path = os.path.join(os.path.dirname(__file__), "USER_GUIDELINE.md")
	with open(guideline_path, encoding="utf-8") as guideline_file:
		return md_to_html(guideline_file.read())
