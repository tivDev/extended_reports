frappe.query_reports["Company Transaction DocType Register"] = {
	onload: function (report) {
		report.page.add_inner_button(__("User Guideline"), function () {
			frappe.call({
				method:
					"extended_reports.extended_reports.report.company_transaction_doctype_register.company_transaction_doctype_register.get_guideline",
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
			reqd: 1,
			default: frappe.defaults.get_user_default("Company"),
		},
		{
			fieldname: "only_with_documents",
			label: __("Only With Documents"),
			fieldtype: "Check",
			default: 1,
		},
		{
			fieldname: "include_excluded_doctypes",
			label: __("Include Excluded DocTypes"),
			fieldtype: "Check",
			default: 0,
		},
		{
			fieldname: "module",
			label: __("Module"),
			fieldtype: "Link",
			options: "Module Def",
		},
	],
};
