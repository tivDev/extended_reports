// Copyright (c) 2026, Ditech and contributors
// For license information, please see license.txt

frappe.query_reports["Employee AL Leave Payment"] = {
	tree: true,
	name_field: "row_id",
	parent_field: "parent_row",
	initial_depth: 1,
	onload: function (report) {
		report.page.add_inner_button(__("User Guideline"), function () {
			frappe.call({
				method:
					"extended_reports.extended_reports.report.employee_al_leave_payment.employee_al_leave_payment.get_guideline",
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
			reqd: 1,
			default: frappe.defaults.get_user_default("Company"),
		},
		{
			fieldname: "date",
			label: __("As Of Date"),
			fieldtype: "Date",
			reqd: 1,
			default: frappe.datetime.get_today(),
		},
		{
			fieldname: "employee_status",
			label: __("Employee Status"),
			fieldtype: "Select",
			options: ["", "Active", "Inactive", "Suspended", "Left"],
			default: "Active",
		},
		{
			fieldname: "department",
			label: __("Department"),
			fieldtype: "MultiSelectList",
			options: "Department",
			get_data: function (txt) {
				return frappe.db.get_link_options("Department", txt, {
					company: frappe.query_report.get_filter_value("company"),
				});
			},
		},
		{
			fieldname: "employee",
			label: __("Employee"),
			fieldtype: "MultiSelectList",
			options: "Employee",
			get_data: function (txt) {
				return frappe.db.get_link_options("Employee", txt, {
					company: frappe.query_report.get_filter_value("company"),
				});
			},
		},
		{
			fieldname: "view",
			label: __("View"),
			fieldtype: "Select",
			options: ["Details", "Summary"],
			default: "Details",
			reqd: 1,
		},
		{
			fieldname: "remaining_al_filter",
			label: __("Remaining AL"),
			fieldtype: "Select",
			options: ["All", "Has Remaining AL", "No Remaining AL"],
			default: "Has Remaining AL",
			reqd: 1,
		},
		{
			fieldname: "divisor_days",
			label: __("Divisor Days"),
			fieldtype: "Select",
			options: ["26", "30", "Custom Days"],
			default: "30",
			reqd: 1,
		},
		{
			fieldname: "custom_days",
			label: __("Custom Days"),
			fieldtype: "Float",
			default: 0,
			depends_on: "eval:doc.divisor_days=='Custom Days'",
			mandatory_depends_on: "eval:doc.divisor_days=='Custom Days'",
		},
	],
};
