frappe.query_reports["Sales Person Target Achievement"] = {
	onload: function (report) {
		report.page.add_inner_button(__("Expand All"), function () {
			if (report.expand_all_rows) {
				report.expand_all_rows();
			}
		});

		report.page.add_inner_button(__("Collapse All"), function () {
			if (report.collapse_all_rows) {
				report.collapse_all_rows();
			}
		});
	},

	filters: [
		{
			fieldname: "period_type",
			label: __("Period Type"),
			fieldtype: "Select",
			options: ["Yearly", "Semester", "Quarterly", "Monthly"].join("\n"),
			default: "Yearly",
			reqd: 1,
		},
		{
			fieldname: "fiscal_year",
			label: __("Fiscal Year"),
			fieldtype: "Link",
			options: "Fiscal Year",
			default: String(new Date().getFullYear()),
			reqd: 1,
		},
		{
			fieldname: "sales_person",
			label: __("Sales Person"),
			fieldtype: "Link",
			options: "Sales Person",
		},
		{
			fieldname: "measure_by",
			label: __("Measure By"),
			fieldtype: "Select",
			options: ["Quantity", "Amount"].join("\n"),
			default: "Quantity",
			reqd: 1,
		},
		{
			fieldname: "hierarchy_sum",
			label: __("Hierarchy Sum"),
			fieldtype: "Select",
			options: ["Include Own + Children", "Children Only", "Own Only"].join("\n"),
			default: "Include Own + Children",
			reqd: 1,
		},
	],

	tree: true,
	name_field: "row_id",
	parent_field: "parent_row_id",
	initial_depth: 1,

	formatter: function (value, row, column, data, default_formatter) {
		let formatted = default_formatter(value, row, column, data);

		if (column.fieldname === "sales_person" && data && cint(data.child_count) > 0) {
			const count = cint(data.child_count);
			const label = count === 1 ? __("1 Subordinate") : __("{0} Subordinates", [count]);
			formatted = `
				${formatted}
				<span class="indicator-pill blue" style="margin-left: 6px; vertical-align: middle;">
					<span class="ellipsis">${label}</span>
				</span>
			`;
		}

		return formatted;
	},
};
