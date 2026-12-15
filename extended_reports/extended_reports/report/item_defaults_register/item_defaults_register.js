frappe.query_reports["Item Defaults Register"] = {
	onload: function (report) {
		report.page.add_inner_button(__("User Guideline"), function () {
			frappe.call({
				method:
					"extended_reports.extended_reports.report.item_defaults_register.item_defaults_register.get_guideline",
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
		},
		{
			fieldname: "item",
			label: __("Item"),
			fieldtype: "Link",
			options: "Item",
		},
		{
			fieldname: "item_group",
			label: __("Item Group"),
			fieldtype: "Link",
			options: "Item Group",
		},
		{
			fieldname: "default_warehouse",
			label: __("Default Warehouse"),
			fieldtype: "Link",
			options: "Warehouse",
		},
	],
};
