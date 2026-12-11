frappe.query_reports["Company Transaction DocType Register"] = {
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
