// Copyright (c) 2026, Extended Reports and contributors
// For license information, please see license.txt

frappe.query_reports["Item Asset Depreciation Register"] = {
	onload: function (report) {
		report.page.add_inner_button(__("User Guideline"), function () {
			frappe.call({
				method:
					"extended_reports.extended_reports.report.item_asset_depreciation_register.item_asset_depreciation_register.get_guideline",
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
			fieldname: "status",
			label: __("Status"),
			fieldtype: "Select",
			options: "\nIn Location\nDisposed\nPartially Depreciated\nFully Depreciated",
			default: "In Location",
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
		},
		{
			fieldname: "asset_category",
			label: __("Asset Category"),
			fieldtype: "Link",
			options: "Asset Category",
		},
		{
			fieldname: "cost_center",
			label: __("Cost Center"),
			fieldtype: "Link",
			options: "Cost Center",
		},
		{
			fieldname: "department",
			label: __("Department"),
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
			fieldname: "only_existing_assets",
			label: __("Only Existing Assets"),
			fieldtype: "Check",
		},
		{
			fieldname: "include_assets_without_item",
			label: __("Include Assets Without Item"),
			fieldtype: "Check",
			default: 0,
		},
		{
			fieldname: "finance_book",
			label: __("Finance Book"),
			fieldtype: "Link",
			options: "Finance Book",
		},
		{
			fieldname: "include_default_book_assets",
			label: __("Include Default FB Assets"),
			fieldtype: "Check",
			default: 1,
		},
		{
			fieldname: "filter_based_on",
			label: __("Period Based On"),
			fieldtype: "Select",
			options: ["Fiscal Year", "Date Range"],
			default: "Fiscal Year",
			reqd: 1,
		},
		{
			fieldname: "from_date",
			label: __("Start Date"),
			fieldtype: "Date",
			default: frappe.datetime.add_months(frappe.datetime.nowdate(), -12),
			depends_on: "eval: doc.filter_based_on == 'Date Range'",
			reqd: 0,
		},
		{
			fieldname: "to_date",
			label: __("End Date"),
			fieldtype: "Date",
			default: frappe.datetime.nowdate(),
			depends_on: "eval: doc.filter_based_on == 'Date Range'",
			reqd: 0,
		},
		{
			fieldname: "from_fiscal_year",
			label: __("Start Year"),
			fieldtype: "Link",
			options: "Fiscal Year",
			default: erpnext.utils.get_fiscal_year(frappe.datetime.get_today()),
			depends_on: "eval: doc.filter_based_on == 'Fiscal Year'",
		},
		{
			fieldname: "to_fiscal_year",
			label: __("End Year"),
			fieldtype: "Link",
			options: "Fiscal Year",
			default: erpnext.utils.get_fiscal_year(frappe.datetime.get_today()),
			depends_on: "eval: doc.filter_based_on == 'Fiscal Year'",
		},
		{
			fieldname: "date_based_on",
			label: __("Date Based On"),
			fieldtype: "Select",
			options: ["Purchase Date", "Available For Use Date"],
			default: "Purchase Date",
			depends_on: "eval: doc.filter_based_on == 'Date Range' || doc.filter_based_on == 'Fiscal Year'",
		},
	],

	formatter: function (value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);

		if (column.fieldname === "status" && data && data.status) {
			const color = {
				"Draft": "red",
				"Submitted": "blue",
				"Partially Depreciated": "orange",
				"Fully Depreciated": "green",
				"In Maintenance": "orange",
				"Out of Order": "red",
				"Sold": "red",
				"Scrapped": "grey",
				"Capitalized": "blue",
				"Decapitalized": "grey",
				"Work In Progress": "orange",
			}[data.status] || "grey";

			return `<span class="indicator-pill ${color}"><span class="ellipsis">${__(data.status)}</span></span>`;
		}

		if (["depreciation_schedule_start_date", "depreciation_schedule_end_date"].includes(column.fieldname) && value) {
			return `<span class="font-weight-bold text-success">${value}</span>`;
		}

		return value;
	},
};
