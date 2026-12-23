import frappe
from frappe import _

from extended_reports.extended_reports.page.sales_person_target_achievement.api import (
	get_period_labels,
	get_sales_person_target_details,
	normalize_item_group,
	normalize_period_type,
)


ITEMS_BY_MEASURE = {
	"Quantity": [
		{"key": "lead", "label": "Lead"},
		{"key": "opportunity", "label": "Opportunity"},
	],
	"Amount": [
		{"key": "quotation", "label": "Quotation"},
		{"key": "sales_order", "label": "Sales Order"},
		{"key": "sales_invoice", "label": "Sales Invoice"},
	],
}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	validate_filters(filters)

	columns = get_columns(filters)
	result = get_report_result(filters)
	data = get_data(filters, result)
	chart = get_chart(filters, result)
	return columns, data, None, chart


def get_report_result(filters):
	return get_sales_person_target_details(
		sales_person=filters.get("sales_person"),
		fiscal_year=filters.get("fiscal_year"),
		measure_by=filters.measure_by,
		period_type=filters.period_type,
		hierarchy_sum=filters.hierarchy_sum,
	)


def validate_filters(filters):
	if not filters.get("fiscal_year"):
		frappe.throw(_("Fiscal Year is required"))

	filters.period_type = normalize_period_type(filters.get("period_type"))
	filters.measure_by = (filters.get("measure_by") or "Quantity").strip().title()
	if filters.measure_by not in ("Quantity", "Amount"):
		filters.measure_by = "Quantity"

	allowed_hierarchy = {"Include Own + Children", "Children Only", "Own Only"}
	filters.hierarchy_sum = (filters.get("hierarchy_sum") or "Include Own + Children").strip()
	if filters.hierarchy_sum not in allowed_hierarchy:
		filters.hierarchy_sum = "Include Own + Children"


def get_visible_items(filters):
	return ITEMS_BY_MEASURE.get(filters.measure_by, ITEMS_BY_MEASURE["Quantity"])


def get_columns(filters):
	measure_label = _("Qty") if filters.measure_by == "Quantity" else _("Amount")
	value_fieldtype = "Float" if filters.measure_by == "Quantity" else "Currency"
	items = get_visible_items(filters)

	columns = [
		{
			"label": _("Sales Person"),
			"fieldname": "sales_person",
			"fieldtype": "Link",
			"options": "Sales Person",
			"width": 220,
		},
		{
			"label": _("Period"),
			"fieldname": "period_label",
			"fieldtype": "Data",
			"width": 110,
		},
		{
			"label": _("Group"),
			"fieldname": "is_group",
			"fieldtype": "Check",
			"width": 70,
		},
	]

	for item in items:
		label = _(item["label"])
		key = item["key"]
		columns.extend([
			{
				"label": _("Target ({0}) {1}").format(measure_label, label),
				"fieldname": f"{key}_target",
				"fieldtype": value_fieldtype,
				"width": 140,
			},
			{
				"label": _("Actual ({0}) {1}").format(measure_label, label),
				"fieldname": f"{key}_actual",
				"fieldtype": value_fieldtype,
				"width": 140,
			},
			{
				"label": _("% {0}").format(label),
				"fieldname": f"{key}_pct",
				"fieldtype": "Percent",
				"width": 90,
			},
		])

	columns.extend([
		{
			"label": _("Target ({0}) Total").format(measure_label),
			"fieldname": "total_target",
			"fieldtype": value_fieldtype,
			"width": 140,
		},
		{
			"label": _("Actual ({0}) Total").format(measure_label),
			"fieldname": "total_actual",
			"fieldtype": value_fieldtype,
			"width": 140,
		},
		{
			"label": _("% Total"),
			"fieldname": "total_pct",
			"fieldtype": "Percent",
			"width": 90,
		},
		{
			"label": _("Employee"),
			"fieldname": "employee",
			"fieldtype": "Link",
			"options": "Employee",
			"width": 180,
		},
	])

	return columns


def get_data(filters, result=None):
	if result is None:
		result = get_report_result(filters)

	rows_by_name = {}
	for row in (result or {}).get("sales_persons") or []:
		name = row.get("sales_person")
		if name:
			rows_by_name[name] = row

	if not rows_by_name:
		return []

	meta = frappe.get_all(
		"Sales Person",
		filters={"name": ["in", list(rows_by_name.keys())]},
		fields=["name", "parent_sales_person", "is_group", "lft", "rgt", "employee"],
		order_by="lft asc, name asc",
	)
	meta_by_name = {m.name: m for m in meta}

	# Indent for visible sales-person hierarchy.
	indent_cache = {}

	def get_indent(name):
		if name in indent_cache:
			return indent_cache[name]

		m = meta_by_name.get(name) or {}
		parent = m.get("parent_sales_person")
		indent = 0
		seen = set()
		while parent and parent in rows_by_name and parent not in seen:
			seen.add(parent)
			indent += 1
			parent = (meta_by_name.get(parent) or {}).get("parent_sales_person")

		indent_cache[name] = indent
		return indent

	visible_items = get_visible_items(filters)
	period_type = normalize_period_type(filters.get("period_type"))
	period_labels = get_period_labels(period_type)

	ordered_names = [m.name for m in meta if m.name in rows_by_name]
	for name in rows_by_name.keys():
		if name not in ordered_names:
			ordered_names.append(name)

	data = []
	for name in ordered_names:
		row = rows_by_name[name]
		m = meta_by_name.get(name) or {}
		target_series = get_item_series(row, period_type=period_type, dataset_key="datasets")
		actual_series = get_item_series(row, period_type=period_type, dataset_key="actual_datasets")

		parent_sales_person = m.get("parent_sales_person") if m.get("parent_sales_person") in rows_by_name else None
		parent_indent = get_indent(name)

		# Parent row: total across selected period labels
		parent_row = {
			"row_id": name,
			"parent_row_id": parent_sales_person,
			"sales_person": name,
			"period_label": _("Total ({0})").format(_(period_type)),
			"is_group": 1 if m.get("is_group") else 0,
			"indent": parent_indent,
			"employee": m.get("employee"),
		}
		_apply_period_values(parent_row, visible_items, period_labels, target_series, actual_series, label_index=None)
		data.append(parent_row)

		# Child rows: one per period label
		for idx, period_label in enumerate(period_labels):
			child_row = {
				"row_id": f"{name}::{idx}",
				"parent_row_id": name,
				"sales_person": "",
				"period_label": period_label,
				"is_group": 0,
				"indent": parent_indent + 1,
				"employee": "",
			}
			_apply_period_values(child_row, visible_items, period_labels, target_series, actual_series, label_index=idx)
			data.append(child_row)

	# Child counts for badge (count actual Sales Person children, not period rows)
	child_count_map = {}
	for row in data:
		parent = row.get("parent_row_id")
		if parent and row.get("sales_person"):
			child_count_map[parent] = child_count_map.get(parent, 0) + 1
	for row in data:
		row["child_count"] = child_count_map.get(row.get("row_id"), 0)

	return data


def _apply_period_values(out, visible_items, period_labels, target_series, actual_series, label_index=None):
	"""Fill item target/actual/% values for one row.
	If label_index is None, sum across all period labels (total row).
	"""
	total_target = 0.0
	total_actual = 0.0

	for item in visible_items:
		key = item["key"]
		if label_index is None:
			target = sum((_safe_num(v) for v in (target_series.get(key) or [])), 0.0)
			actual = sum((_safe_num(v) for v in (actual_series.get(key) or [])), 0.0)
		else:
			target = _safe_num((target_series.get(key) or [])[label_index]) if label_index < len(target_series.get(key) or []) else 0.0
			actual = _safe_num((actual_series.get(key) or [])[label_index]) if label_index < len(actual_series.get(key) or []) else 0.0

		out[f"{key}_target"] = target
		out[f"{key}_actual"] = actual
		out[f"{key}_pct"] = (actual / target * 100.0) if target else 0.0
		total_target += target
		total_actual += actual

	out["total_target"] = total_target
	out["total_actual"] = total_actual
	out["total_pct"] = (total_actual / total_target * 100.0) if total_target else 0.0


def get_chart(filters, result=None):
	result = result or {}
	rows = (result or {}).get("sales_persons") or []
	if not rows:
		return None

	period_type = normalize_period_type(filters.get("period_type"))
	period_labels = get_period_labels(period_type)
	visible_items = get_visible_items(filters)

	rows_by_name = {r.get("sales_person"): r for r in rows if r.get("sales_person")}
	if not rows_by_name:
		return None

	# Avoid double-counting hierarchy: use selected row, or top-level visible rows.
	selected = (filters.get("sales_person") or "").strip()
	if selected and selected in rows_by_name:
		chart_rows = [rows_by_name[selected]]
	else:
		meta = frappe.get_all(
			"Sales Person",
			filters={"name": ["in", list(rows_by_name.keys())]},
			fields=["name", "parent_sales_person"],
		)
		parent_map = {m.name: m.parent_sales_person for m in meta}
		chart_rows = [row for name, row in rows_by_name.items() if parent_map.get(name) not in rows_by_name]
		if not chart_rows:
			chart_rows = list(rows_by_name.values())

	# Separate bars per visible item (no summing across items).
	color_pairs = {
		"lead": ("#03045e", "#d90429"),
		"opportunity": ("#0077b6", "#ef476f"),
		"quotation": ("#03045e", "#d90429"),
		"sales_order": ("#0077b6", "#ef476f"),
		"sales_invoice": ("#00b4d8", "#f77f00"),
	}
	datasets = []
	colors = []
	for item in visible_items:
		key = item["key"]
		label = _(item["label"])
		target_values = [0.0] * len(period_labels)
		actual_values = [0.0] * len(period_labels)

		for row in chart_rows:
			target_series = get_item_series(row, period_type=period_type, dataset_key="datasets")
			actual_series = get_item_series(row, period_type=period_type, dataset_key="actual_datasets")
			for idx in range(len(period_labels)):
				target_values[idx] += _safe_num((target_series.get(key) or [])[idx]) if idx < len(target_series.get(key) or []) else 0.0
				actual_values[idx] += _safe_num((actual_series.get(key) or [])[idx]) if idx < len(actual_series.get(key) or []) else 0.0

		target_color, actual_color = color_pairs.get(key, ("#03045e", "#d90429"))
		datasets.append({"name": _("{0} Target").format(label), "values": [round(v, 3) for v in target_values]})
		datasets.append({"name": _("{0} Actual").format(label), "values": [round(v, 3) for v in actual_values]})
		colors.extend([target_color, actual_color])

	return {
		"data": {
			"labels": period_labels,
			"datasets": datasets,
		},
		"type": "bar",
		"colors": colors,
		"barOptions": {"spaceRatio": 0.3},
	}


def get_item_series(sales_person_row, period_type=None, dataset_key="datasets"):
	"""Extract per-item per-period values from API chart datasets for the selected period type."""
	period_type = normalize_period_type(period_type)
	charts = (sales_person_row or {}).get("charts") or {}
	chart = charts.get(period_type.lower()) or (sales_person_row or {}).get("chart") or {}
	datasets = chart.get(dataset_key) or []
	labels = chart.get("labels") or get_period_labels(period_type)
	size = len(labels)

	series = {
		"lead": [0.0] * size,
		"opportunity": [0.0] * size,
		"quotation": [0.0] * size,
		"sales_order": [0.0] * size,
		"sales_invoice": [0.0] * size,
	}

	for ds in datasets:
		key = (ds.get("key") or "").strip().lower()
		group = normalize_item_group(ds.get("label"))
		label_key = {
			"Lead": "lead",
			"Opportunity": "opportunity",
			"Quotation": "quotation",
			"Sales Order": "sales_order",
			"Sales Invoice": "sales_invoice",
		}.get(group)

		final_key = key if key in series else label_key
		if final_key not in series:
			continue

		data_vals = ds.get("data") or []
		series[final_key] = [_safe_num(data_vals[i]) if i < len(data_vals) else 0.0 for i in range(size)]

	return series


def _safe_num(value):
	try:
		return float(value or 0)
	except Exception:
		return 0.0
