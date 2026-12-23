import os

import frappe
from frappe import _
from frappe.utils import getdate, md_to_html


@frappe.whitelist()
def get_sales_person_target_details(sales_person=None, fiscal_year=None, measure_by=None, period_type=None, hierarchy_sum=None):
	"""Return Sales Person target details for the Sales Person Target Achievement page.

	Uses the customized Sales Person child table `target_team` (DocType: Target Doc).

	Args:
		sales_person: Optional Sales Person name (Link: Sales Person).
		fiscal_year: Required Fiscal Year filter (Link: Fiscal Year).
		measure_by: "Quantity" or "Amount" (controls selected target value).
		period_type: Yearly/Semester/Quarterly/Monthly (controls chart period split).
		hierarchy_sum: "Include Own + Children" or "Children Only".

	Returns:
		dict: Sales Person info and Target Detail rows.
	"""
	normalized_measure_by = normalize_measure_by(measure_by)
	normalized_period_type = normalize_period_type(period_type)
	normalized_hierarchy_sum = normalize_hierarchy_sum(hierarchy_sum)
	labels = get_period_labels(normalized_period_type)

	if not fiscal_year:
		return {
			"sales_person": sales_person or None,
			"sales_person_name": None,
			"fiscal_year": None,
			"measure_by": normalized_measure_by,
			"period_type": normalized_period_type,
			"hierarchy_sum": normalized_hierarchy_sum,
			"target_field": "target_qty" if normalized_measure_by == "Quantity" else "target__amount",
			"targets": [],
			"sales_persons": [],
			"labels": labels,
			"total_target_qty": 0,
			"total_target_amount": 0,
			"total_target_value": 0,
			"message": _("Please select a Fiscal Year."),
		}

	if not frappe.db.exists("Fiscal Year", fiscal_year):
		frappe.throw(_("Fiscal Year {0} does not exist.").format(fiscal_year))

	if sales_person:
		if not frappe.db.exists("Sales Person", sales_person):
			frappe.throw(_("Sales Person {0} does not exist.").format(sales_person))

		if not frappe.has_permission("Sales Person", "read", sales_person):
			frappe.throw(
				_("Not permitted to read Sales Person {0}.").format(sales_person),
				frappe.PermissionError,
			)

	# Load all enabled sales persons for hierarchy rollup (H1).
	all_sales_persons = frappe.get_all(
		"Sales Person",
		fields=["name", "sales_person_name", "lft", "rgt", "parent_sales_person", "is_group"],
		filters={"enabled": 1},
		order_by="lft asc, name asc",
	)
	allowed = [sp for sp in all_sales_persons if frappe.has_permission("Sales Person", "read", sp.name)]
	by_name = {sp.name: sp for sp in allowed}

	# Build own target rows per sales person (filtered by fiscal year).
	own_rows = {}
	for sp in allowed:
		doc = frappe.get_doc("Sales Person", sp.name)
		rows = []
		for row in doc.get("target_team") or []:
			if row.fiscal_year != fiscal_year:
				continue
			target_qty = row.get("target_qty") or 0
			target_amount = row.get("target__amount") or 0
			rows.append({
				"name": row.name,
				"item_group": row.item_group,
				"fiscal_year": row.fiscal_year,
				"target_qty": target_qty,
				"target__amount": target_amount,
				"target_amount": target_amount,  # compatibility alias
				"target_value": target_qty if normalized_measure_by == "Quantity" else target_amount,
				"target_distribution": row.get("target_distribution"),
			})
		own_rows[sp.name] = rows

	def is_descendant(parent, child):
		return (child.lft or 0) > (parent.lft or 0) and (child.rgt or 0) < (parent.rgt or 0)

	children_map = {}
	for sp in allowed:
		parent = sp.get("parent_sales_person")
		if parent and parent in by_name:
			children_map.setdefault(parent, []).append(sp)
	for parent_name in children_map:
		children_map[parent_name].sort(key=lambda x: ((x.lft or 0), x.name))

	def get_direct_children(sp_name):
		return children_map.get(sp_name, [])

	def get_descendant_names(sp_name):
		names = []
		for child in get_direct_children(sp_name):
			names.append(child.name)
			names.extend(get_descendant_names(child.name))
		return names

	# Bottom-up rolled values for hierarchy sum.
	rolled_cache = {}

	def get_rolled_rows(sp_name):
		if sp_name in rolled_cache:
			return rolled_cache[sp_name]

		own = own_rows.get(sp_name, [])
		direct_children = get_direct_children(sp_name)

		child_rolled = []
		for child in direct_children:
			child_rolled.extend(get_rolled_rows(child.name))

		if normalized_hierarchy_sum == "Own Only":
			rolled = list(own)
		elif not child_rolled:
			# No children (or no child rolled data) => keep own data.
			rolled = list(own)
		elif normalized_hierarchy_sum == "Children Only":
			rolled = list(child_rolled)
		else:
			rolled = list(own) + list(child_rolled)

		rolled_cache[sp_name] = rolled
		return rolled

	def get_actual_sales_persons(sp_name):
		direct_children = get_direct_children(sp_name)
		descendant_names = get_descendant_names(sp_name)

		if normalized_hierarchy_sum == "Own Only":
			return [sp_name]

		# If no descendants, keep own for both modes.
		if not descendant_names:
			return [sp_name]

		if normalized_hierarchy_sum == "Children Only":
			return descendant_names

		return [sp_name] + descendant_names

	def build_charts(rows, actual_sales_persons=None, fiscal_year=None):
		charts = {}
		distribution_cache = {}
		for pt in ["Yearly", "Semester", "Quarterly", "Monthly"]:
			pt_labels = get_period_labels(pt)
			chart_totals = {g: [0.0 for _ in pt_labels] for g in ["Lead", "Opportunity", "Quotation", "Sales Order", "Sales Invoice"]}
			for row in rows:
				group = normalize_item_group(row.get("item_group"))
				if group not in chart_totals:
					continue
				amount = float((row.get("target_qty") or 0) if normalized_measure_by == "Quantity" else (row.get("target__amount") or 0))
				period_values = split_amount_by_period(
					amount=amount,
					period_type=pt,
					distribution_id=row.get("target_distribution"),
					cache=distribution_cache,
					measure_by=normalized_measure_by,
				)
				for i, val in enumerate(period_values):
					chart_totals[group][i] += val

			actuals = get_actuals_by_item_group(
				sales_persons=actual_sales_persons or [],
				fiscal_year=fiscal_year,
				period_type=pt,
				labels=pt_labels,
			)

			charts[pt.lower()] = {
				"period_type": pt,
				"labels": pt_labels,
				"datasets": _chart_datasets_from_totals(chart_totals),
				"actual_datasets": _chart_datasets_from_totals(actuals),
			}
		return charts

	# Determine which sales persons to display.
	if sales_person:
		display_sales_persons = [by_name[sales_person]] if sales_person in by_name else []
	else:
		# Show only sales persons that have matching own rows OR descendants with matching rows.
		display_sales_persons = []
		for sp in allowed:
			has_own = bool(own_rows.get(sp.name))
			has_desc = any(own_rows.get(other.name) for other in allowed if is_descendant(sp, other))
			if has_own or has_desc:
				display_sales_persons.append(sp)

	sales_person_rows = []
	all_targets = []
	for sp in display_sales_persons:
		own = own_rows.get(sp.name, [])
		rolled_rows = get_rolled_rows(sp.name)
		actual_sales_persons = get_actual_sales_persons(sp.name)

		row_payload = {
			"sales_person": sp.name,
			"sales_person_name": sp.sales_person_name or sp.name,
			"is_group": 1 if sp.get("is_group") else 0,
			"targets": own,  # keep own targets in payload
			"total_target_qty": sum((t["target_qty"] for t in rolled_rows), 0),
			"total_target_amount": sum((t["target__amount"] for t in rolled_rows), 0),
			"total_target_value": sum((t["target_value"] for t in rolled_rows), 0),
			"charts": build_charts(rolled_rows, actual_sales_persons=actual_sales_persons, fiscal_year=fiscal_year),
		}
		row_payload["chart"] = row_payload["charts"].get(normalized_period_type.lower())
		sales_person_rows.append(row_payload)

		for t in own:
			all_targets.append({**t, "sales_person": sp.name, "sales_person_name": sp.sales_person_name or sp.name})

	selected_sales_person = sales_person_rows[0] if sales_person and sales_person_rows else None

	return {
		"sales_person": selected_sales_person["sales_person"] if selected_sales_person else (sales_person or None),
		"sales_person_name": selected_sales_person["sales_person_name"] if selected_sales_person else None,
		"fiscal_year": fiscal_year,
		"measure_by": normalized_measure_by,
		"period_type": normalized_period_type,
		"hierarchy_sum": normalized_hierarchy_sum,
		"target_field": "target_qty" if normalized_measure_by == "Quantity" else "target__amount",
		"targets": selected_sales_person["targets"] if selected_sales_person else all_targets,
		"sales_persons": sales_person_rows,
		"labels": labels,
		"total_target_qty": sum((row["total_target_qty"] for row in sales_person_rows), 0),
		"total_target_amount": sum((row["total_target_amount"] for row in sales_person_rows), 0),
		"total_target_value": sum((row["total_target_value"] for row in sales_person_rows), 0),
	}


def get_actuals_by_item_group(sales_persons, fiscal_year, period_type, labels):
	"""Get actual values per item group for chart periods.

	Rules:
	- Lead / Opportunity: count records (creation between FY start/end, docstatus != 2)
	- Quotation / Sales Order / Sales Invoice: sum grand_total (submitted docstatus=1)
	  by transaction/posting date between FY start/end
	- Sales Person filter via Sales Team when available (Lead has no Sales Team).
	"""
	groups = ["Lead", "Opportunity", "Quotation", "Sales Order", "Sales Invoice"]
	result = {g: [0.0 for _ in labels] for g in groups}
	if not fiscal_year:
		return result

	fy = frappe.db.get_value("Fiscal Year", fiscal_year, ["year_start_date", "year_end_date"], as_dict=True)
	if not fy or not fy.year_start_date or not fy.year_end_date:
		return result

	start_date = getdate(fy.year_start_date)
	end_date = getdate(fy.year_end_date)
	start_dt = f"{start_date} 00:00:00"
	end_dt = f"{end_date} 23:59:59"

	lead_doctype = "Lead" if frappe.db.exists("DocType", "Lead") else ("Request Create Customer" if frappe.db.exists("DocType", "Request Create Customer") else "Lead")

	config = {
		"Lead": {"doctype": lead_doctype, "mode": "count", "date_field": "creation", "use_sales_team": False, "submitted_only": False, "use_datetime": True},
		"Opportunity": {"doctype": "Opportunity", "mode": "count", "date_field": "creation", "use_sales_team": True, "submitted_only": False, "use_datetime": True},
		"Quotation": {"doctype": "Quotation", "mode": "sum", "value_field": "grand_total", "date_field": "transaction_date", "use_sales_team": True, "submitted_only": True, "use_datetime": False},
		"Sales Order": {"doctype": "Sales Order", "mode": "sum", "value_field": "grand_total", "date_field": "transaction_date", "use_sales_team": True, "submitted_only": True, "use_datetime": False},
		"Sales Invoice": {"doctype": "Sales Invoice", "mode": "sum", "value_field": "grand_total", "date_field": "posting_date", "use_sales_team": True, "submitted_only": True, "use_datetime": False},
	}

	for group, cfg in config.items():
		rows = _get_actual_rows(cfg, sales_persons, start_date, end_date, start_dt, end_dt)
		for row in rows:
			bucket = get_period_bucket(row.get("doc_date"), period_type, labels)
			if bucket is None:
				continue
			result[group][bucket] += float(row.get("value") or 0)

	return result


def _get_actual_rows(cfg, sales_persons, start_date, end_date, start_dt, end_dt):
	doctype = cfg["doctype"]
	date_field = cfg["date_field"]
	mode = cfg["mode"]
	submitted_only = cfg.get("submitted_only")
	use_datetime = cfg.get("use_datetime")

	params = {}
	conditions = []

	if submitted_only:
		conditions.append("d.docstatus = 1")
	else:
		conditions.append("d.docstatus != 2")

	if use_datetime:
		conditions.append(f"d.{date_field} between %(start_dt)s and %(end_dt)s")
		params["start_dt"] = start_dt
		params["end_dt"] = end_dt
	else:
		conditions.append(f"d.{date_field} between %(start_date)s and %(end_date)s")
		params["start_date"] = str(start_date)
		params["end_date"] = str(end_date)

	# Match actuals by document sales_person field (customized schema).
	if sales_persons:
		conditions.append("d.sales_person in %(sales_persons)s")
		params["sales_persons"] = tuple(sales_persons)

	if mode == "count":
		query = f"""
			select d.{date_field} as doc_date, 1 as value
			from `tab{doctype}` d
			where {" and ".join(conditions)}
			group by d.name, d.{date_field}
		"""
	else:
		query = f"""
			select d.{date_field} as doc_date, d.{cfg['value_field']} as value
			from `tab{doctype}` d
			where {" and ".join(conditions)}
			group by d.name, d.{date_field}, d.{cfg['value_field']}
		"""

	return frappe.db.sql(query, params, as_dict=True)


def get_period_bucket(date_value, period_type, labels):
	if not date_value:
		return None
	d = getdate(date_value)
	month_index = d.month - 1  # 0-based

	if period_type == "Monthly":
		return month_index if 0 <= month_index < 12 else None
	if period_type == "Quarterly":
		q = month_index // 3
		return q if 0 <= q < 4 else None
	if period_type == "Semester":
		s = 0 if month_index < 6 else 1
		return s
	# Yearly
	return 0 if labels else None


def normalize_measure_by(measure_by):
	"""Normalize Measure By filter to supported values."""
	if (measure_by or "").strip().lower() == "quantity":
		return "Quantity"
	return "Amount"


def normalize_hierarchy_sum(hierarchy_sum):
	"""Normalize hierarchy sum mode."""
	value = (hierarchy_sum or "").strip().lower()
	if value == "children only":
		return "Children Only"
	if value == "own only":
		return "Own Only"
	return "Include Own + Children"



@frappe.whitelist()
def get_summary_counts(sales_person=None, fiscal_year=None):
	"""Return summary card counts for the selected Fiscal Year.

	Rules (as requested):
	- Fiscal Year is required; use Fiscal Year year_start_date/year_end_date.
	- Filter by creation between year_start_date and year_end_date.
	- Submittable doctypes (Quotation, Sales Order, Sales Invoice): docstatus = 1.
	- Non-submittable doctypes (Lead, Opportunity): docstatus != 2 (not cancelled).
	- Sales Person filter is applied when provided (via Sales Team where applicable).
	  Lead has no Sales Team field in standard schema, so Sales Person filter is not applied to Lead.
	"""
	if not fiscal_year:
		return {
			"fiscal_year": None,
			"sales_person": sales_person or None,
			"year_start_date": None,
			"year_end_date": None,
			"counts": _empty_summary_counts(),
			"message": _("Please select a Fiscal Year."),
		}

	if not frappe.db.exists("Fiscal Year", fiscal_year):
		frappe.throw(_("Fiscal Year {0} does not exist.").format(fiscal_year))

	fy = frappe.db.get_value(
		"Fiscal Year",
		fiscal_year,
		["year_start_date", "year_end_date"],
		as_dict=True,
	)
	if not fy or not fy.year_start_date or not fy.year_end_date:
		frappe.throw(_("Fiscal Year {0} does not have valid start/end dates.").format(fiscal_year))

	start_date = getdate(fy.year_start_date)
	end_date = getdate(fy.year_end_date)
	start_dt = f"{start_date} 00:00:00"
	end_dt = f"{end_date} 23:59:59"

	counts = {
		"lead": _count_doc(
			doctype="Lead",
			start_dt=start_dt,
			end_dt=end_dt,
			sales_person=sales_person,
			submitted_only=False,
			use_sales_team=False,
		),
		"opportunity": _count_doc(
			doctype="Opportunity",
			start_dt=start_dt,
			end_dt=end_dt,
			sales_person=sales_person,
			submitted_only=False,
			use_sales_team=True,
		),
		"quotation": _count_doc(
			doctype="Quotation",
			start_dt=start_dt,
			end_dt=end_dt,
			sales_person=sales_person,
			submitted_only=True,
			use_sales_team=True,
		),
		"sales_order": _count_doc(
			doctype="Sales Order",
			start_dt=start_dt,
			end_dt=end_dt,
			sales_person=sales_person,
			submitted_only=True,
			use_sales_team=True,
		),
		"sales_invoice": _count_doc(
			doctype="Sales Invoice",
			start_dt=start_dt,
			end_dt=end_dt,
			sales_person=sales_person,
			submitted_only=True,
			use_sales_team=True,
		),
	}

	return {
		"fiscal_year": fiscal_year,
		"sales_person": sales_person or None,
		"year_start_date": str(start_date),
		"year_end_date": str(end_date),
		"counts": counts,
	}


def _count_doc(doctype, start_dt, end_dt, sales_person=None, submitted_only=False, use_sales_team=False):
	"""Count docs by creation date range and status rules."""
	params = {
		"start_dt": start_dt,
		"end_dt": end_dt,
	}
	conditions = ["d.creation between %(start_dt)s and %(end_dt)s"]

	if submitted_only:
		conditions.append("d.docstatus = 1")
	else:
		conditions.append("d.docstatus != 2")

	join_sales_team = ""
	if sales_person and use_sales_team:
		join_sales_team = """
			inner join `tabSales Team` st
				on st.parent = d.name
				and st.parenttype = %(doctype)s
				and st.sales_person = %(sales_person)s
		"""
		params["doctype"] = doctype
		params["sales_person"] = sales_person

	query = f"""
		select count(distinct d.name)
		from `tab{doctype}` d
		{join_sales_team}
		where {" and ".join(conditions)}
	"""

	return frappe.db.sql(query, params)[0][0] or 0


def _empty_summary_counts():
	return {
		"lead": 0,
		"opportunity": 0,
		"quotation": 0,
		"sales_order": 0,
		"sales_invoice": 0,
	}


@frappe.whitelist()
def get_target_distribution_chart_data(sales_person=None, fiscal_year=None, measure_by=None, period_type=None):
	"""Return stacked chart data for Sales Person targets split by Monthly Distribution.

	- Data source: Target Doc rows from Sales Person.target_team
	- Measure: target_qty or target__amount
	- Period Type: Yearly (1), Semester (2), Quarterly (4), Monthly (12)
	"""
	normalized_measure_by = normalize_measure_by(measure_by)
	normalized_period_type = normalize_period_type(period_type)
	labels = get_period_labels(normalized_period_type)
	item_groups = ["Lead", "Opportunity", "Quotation", "Sales Order", "Sales Invoice"]

	if not fiscal_year:
		return {
			"fiscal_year": None,
			"sales_person": sales_person or None,
			"measure_by": normalized_measure_by,
			"period_type": normalized_period_type,
			"labels": labels,
			"datasets": _empty_chart_datasets(item_groups, len(labels)),
			"message": _("Please select a Fiscal Year."),
		}

	if not frappe.db.exists("Fiscal Year", fiscal_year):
		frappe.throw(_("Fiscal Year {0} does not exist.").format(fiscal_year))

	if sales_person:
		if not frappe.db.exists("Sales Person", sales_person):
			frappe.throw(_("Sales Person {0} does not exist.").format(sales_person))
		if not frappe.has_permission("Sales Person", "read", sales_person):
			frappe.throw(
				_("Not permitted to read Sales Person {0}.").format(sales_person),
				frappe.PermissionError,
			)
		sales_person_names = [sales_person]
	else:
		sales_person_names = frappe.get_all("Sales Person", filters={"enabled": 1}, pluck="name", order_by="lft asc, name asc")

	# Initialize totals: item_group -> [period values]
	totals = {group: [0.0 for _ in labels] for group in item_groups}
	distribution_cache = {}

	for name in sales_person_names:
		if not frappe.has_permission("Sales Person", "read", name):
			continue

		doc = frappe.get_doc("Sales Person", name)
		for row in doc.get("target_team") or []:
			if row.fiscal_year != fiscal_year:
				continue

			group = normalize_item_group(row.item_group)
			if group not in totals:
				continue

			amount = (row.get("target_qty") or 0) if normalized_measure_by == "Quantity" else (row.get("target__amount") or 0)
			amount = float(amount or 0)
			period_values = split_amount_by_period(
				amount=amount,
				period_type=normalized_period_type,
				distribution_id=row.get("target_distribution"),
				cache=distribution_cache,
				measure_by=normalized_measure_by,
			)
			for i, val in enumerate(period_values):
				totals[group][i] += val

	return {
		"fiscal_year": fiscal_year,
		"sales_person": sales_person or None,
		"measure_by": normalized_measure_by,
		"period_type": normalized_period_type,
		"labels": labels,
		"datasets": _chart_datasets_from_totals(totals),
	}


def normalize_period_type(period_type):
	value = (period_type or "").strip().lower()
	if value == "semester":
		return "Semester"
	if value == "quarterly":
		return "Quarterly"
	if value == "monthly":
		return "Monthly"
	return "Yearly"


def normalize_item_group(item_group):
	value = (item_group or "").strip().lower()
	mapping = {
		"lead": "Lead",
		"opportunity": "Opportunity",
		"quotation": "Quotation",
		"sales order": "Sales Order",
		"sales_order": "Sales Order",
		"sales invoice": "Sales Invoice",
		"sales_invoice": "Sales Invoice",
	}
	return mapping.get(value)


def normalize_item_group_key(item_group):
	value = (item_group or "").strip().lower().replace(" ", "_")
	return value or None


def get_period_labels(period_type):
	if period_type == "Monthly":
		return ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
	if period_type == "Quarterly":
		return ["Q1", "Q2", "Q3", "Q4"]
	if period_type == "Semester":
		return ["S1", "S2"]
	return ["Year"]


def split_amount_by_period(amount, period_type, distribution_id=None, cache=None, measure_by=None):
	labels = get_period_labels(period_type)
	if not amount:
		return [0.0 for _ in labels]

	monthly_pct = get_monthly_percentages(distribution_id, cache=cache, measure_by=measure_by)
	monthly_values = [(amount * (monthly_pct[i] / 100.0)) for i in range(12)]

	if period_type == "Monthly":
		return monthly_values
	if period_type == "Quarterly":
		return [
			sum(monthly_values[0:3]),
			sum(monthly_values[3:6]),
			sum(monthly_values[6:9]),
			sum(monthly_values[9:12]),
		]
	if period_type == "Semester":
		return [sum(monthly_values[0:6]), sum(monthly_values[6:12])]
	return [sum(monthly_values)]


def get_monthly_percentages(distribution_id, cache=None, measure_by=None):
	cache = cache if cache is not None else {}
	cache_key = (distribution_id, (measure_by or "").strip().lower())
	if cache_key in cache:
		return cache[cache_key]

	# Default: even distribution
	default = [100.0 / 12.0] * 12
	if not distribution_id or not frappe.db.exists("Monthly Distribution", distribution_id):
		cache[cache_key] = default
		return default

	rows = frappe.get_all(
		"Monthly Distribution Percentage",
		filters={"parent": distribution_id, "parenttype": "Monthly Distribution"},
		fields=["idx", "month", "percentage_allocation", "percentage_allocation_amount"],
		order_by="idx asc",
	)

	if len(rows) != 12:
		cache[cache_key] = default
		return default

	use_amount_pct = (measure_by or "").strip().lower() == "amount"
	pcts = []
	for row in rows:
		if use_amount_pct:
			pcts.append(float(row.get("percentage_allocation_amount") or 0))
		else:
			pcts.append(float(row.get("percentage_allocation") or 0))

	total = sum(pcts)
	if total <= 0:
		cache[cache_key] = default
		return default

	# Normalize slight rounding differences to 100%
	if abs(total - 100.0) > 0.0001:
		pcts = [(p * 100.0 / total) for p in pcts]

	cache[cache_key] = pcts
	return pcts


def _empty_chart_datasets(item_groups, size):
	return [{"label": group, "key": normalize_item_group_key(group), "data": [0 for _ in range(size)]} for group in item_groups]


def _chart_datasets_from_totals(totals):
	item_groups = ["Lead", "Opportunity", "Quotation", "Sales Order", "Sales Invoice"]
	datasets = []
	for group in item_groups:
		values = totals.get(group) or []
		datasets.append({
			"label": group,
			"key": normalize_item_group_key(group),
			"data": [round(v, 3) for v in values],
		})
	return datasets


@frappe.whitelist()
def get_guideline():
	"""Return the page user guideline as HTML."""
	guideline_path = os.path.join(os.path.dirname(__file__), "GUIDELINE.md")
	with open(guideline_path, "r", encoding="utf-8") as f:
		content = f.read()
	return md_to_html(content)
