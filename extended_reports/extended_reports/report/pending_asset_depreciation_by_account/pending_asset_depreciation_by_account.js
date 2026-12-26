// Copyright (c) 2026, Extended Reports and contributors
// For license information, please see license.txt

function validate_pending_dep_date_range(changed_field) {
	const from_date = frappe.query_report.get_filter_value("from_date");
	const to_date = frappe.query_report.get_filter_value("to_date");
	if (!(from_date && to_date)) return;
	if (frappe.datetime.get_diff(from_date, to_date) <= 0) return;

	frappe.show_alert({
		title: __("Invalid Date Range"),
		message: __("From Date cannot be after To Date"),
		indicator: "red",
	});

	// Auto-correct the field the user just changed to keep the range valid.
	if (changed_field === "from_date") {
		frappe.query_report.set_filter_value("from_date", to_date);
	} else {
		frappe.query_report.set_filter_value("to_date", from_date);
	}
}

frappe.query_reports["Pending Asset Depreciation by Account"] = {
	onload: function (report) {
		report.page.add_inner_button(__("User Guideline"), function () {
			frappe.call({
				method:
					"extended_reports.extended_reports.report.pending_asset_depreciation_by_account.pending_asset_depreciation_by_account.get_guideline",
				freeze: true,
				freeze_message: __("Loading guideline..."),
				callback: function (r) {
					if (!r.message) {
						return;
					}

					const dialog = new frappe.ui.Dialog({
						title: __("User Guideline"),
						size: "large",
						fields: [
							{
								fieldtype: "HTML",
								fieldname: "guideline",
							},
						],
					});
					dialog.fields_dict.guideline.set_value(r.message);
					dialog.show();
				},
			});
		});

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
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
			reqd: 1,
		},
		{
			fieldname: "view",
			label: __("View"),
			fieldtype: "Select",
			options: ["Asset & Schedule Detail", "Account Summary", "Account Summary with Item"],
			default: "Asset & Schedule Detail",
			reqd: 1,
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			on_change: function () {
				validate_pending_dep_date_range("from_date");
			},
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
			on_change: function () {
				validate_pending_dep_date_range("to_date");
			},
		},
		{
			fieldname: "finance_book",
			label: __("Finance Book"),
			fieldtype: "Link",
			options: "Finance Book",
		},
		{
			fieldname: "only_depreciation_account_type",
			label: __("Only Depreciation Account Type"),
			fieldtype: "Check",
			default: 0,
		},
		{
			fieldname: "depreciation_account",
			label: __("Depreciation Account"),
			fieldtype: "Link",
			options: "Account",
			get_query: function () {
				const company = frappe.query_report.get_filter_value("company");
				const only_depreciation_account_type = frappe.query_report.get_filter_value("only_depreciation_account_type");
				return {
					filters: {
						...(only_depreciation_account_type ? { account_type: "Depreciation" } : {}),
						is_group: 0,
						...(company ? { company } : {}),
					},
				};
			},
		},
		{
			fieldname: "asset_category",
			label: __("Asset Category"),
			fieldtype: "Link",
			options: "Asset Category",
		},
		{
			fieldname: "item_code",
			label: __("Item"),
			fieldtype: "Link",
			options: "Item",
		},
		{
			fieldname: "asset",
			label: __("Asset"),
			fieldtype: "Link",
			options: "Asset",
			get_query: function () {
				const company = frappe.query_report.get_filter_value("company");
				const item_code = frappe.query_report.get_filter_value("item_code");
				return {
					filters: {
						docstatus: 1,
						...(company ? { company } : {}),
						...(item_code ? { item_code } : {}),
					},
				};
			},
		},
		{
			fieldname: "asset_cost_center",
			label: __("Asset Cost Center"),
			fieldtype: "Link",
			options: "Cost Center",
			get_query: function () {
				const company = frappe.query_report.get_filter_value("company");
				return {
					filters: {
						...(company ? { company } : {}),
					},
				};
			},
		},
		{
			fieldname: "asset_department",
			label: __("Asset Department"),
			fieldtype: "Link",
			options: "Department",
			get_query: function () {
				const company = frappe.query_report.get_filter_value("company");
				return {
					filters: {
						...(company ? { company } : {}),
					},
				};
			},
		},
		{
			fieldname: "custodian_department",
			label: __("Custodian Department"),
			fieldtype: "Link",
			options: "Department",
			get_query: function () {
				const company = frappe.query_report.get_filter_value("company");
				return {
					filters: {
						...(company ? { company } : {}),
					},
				};
			},
		},
		{
			fieldname: "include_posted",
			label: __("Include Posted"),
			fieldtype: "Check",
			default: 0,
		},
	],

	tree: true,
	name_field: "row_id",
	parent_field: "parent_row_id",
	initial_depth: 1,

	formatter: function (value, row, column, data, default_formatter) {
		let formatted = default_formatter(value, row, column, data);

		if (column.fieldname === "posting_status" && data && data.posting_status) {
			const color = {
				"Pending": "orange",
				"Overdue": "red",
				"Posted": "green",
			}[data.posting_status] || "grey";

			formatted = `<span class="indicator-pill ${color}"><span class="ellipsis">${__(data.posting_status)}</span></span>`;
		}

		if (column.fieldname === "account_asset_label" && data && data.is_group && data.indent === 0) {
			const count = cint(data.asset_count || 0);
			const label = count === 1 ? __("1 Asset") : __("{0} Assets", [count]);
			formatted = `
				<span class="font-weight-bold">${formatted}</span>
				<span class="indicator-pill blue" style="margin-left: 6px; vertical-align: middle;">
					<span class="ellipsis">${label}</span>
				</span>
			`;
		}

		if (column.fieldname === "account_asset_label" && data && data.is_group && data.indent === 1) {
			const count = cint(data.asset_count || 0);
			const label = count === 1 ? __("1 Row") : __("{0} Rows", [count]);
			formatted = `
				<span class="font-weight-bold">${formatted}</span>
				<span class="indicator-pill gray" style="margin-left: 6px; vertical-align: middle;">
					<span class="ellipsis">${label}</span>
				</span>
			`;
		}

		if (column.fieldname === "pending_amount" && data && value) {
			formatted = `<span class="font-weight-bold text-danger">${formatted}</span>`;
		}

		if (column.fieldname === "total_pending_amount" && data && value) {
			formatted = `<span class="font-weight-bold text-danger">${formatted}</span>`;
		}

		if (column.fieldname && column.fieldname.startsWith("m_") && data && value) {
			formatted = `<span class="text-danger">${formatted}</span>`;
		}

		return formatted;
	},
};
