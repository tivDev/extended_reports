frappe.query_reports["Warehouse Item Stock Tree"] = {
	onload: function (report) {
		report.page.add_inner_button(__("User Guideline"), function () {
			frappe.call({
				method:
					"extended_reports.extended_reports.report.warehouse_item_stock_tree.warehouse_item_stock_tree.get_guideline",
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

		report.page.add_inner_button(__("Clear Filters"), function () {
			const skip = ["company"];
			(report.filters || []).forEach((f) => {
				if (skip.includes(f.df.fieldname)) return;
				const value = f.df.fieldtype === "Check" ? 0 : "";
				report.set_filter_value(f.df.fieldname, value);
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
			fieldname: "warehouse",
			label: __("Warehouse"),
			fieldtype: "Link",
			options: "Warehouse",
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
		},
		{
			fieldname: "include_zero_stock",
			label: __("Include Zero Stock"),
			fieldtype: "Check",
			default: 0,
		},
	],
	tree: true,
	parent_field: "warehouse",
	initial_depth: 2,
	formatter: function (value, row, column, data, default_formatter) {
		const raw_value = data && column.fieldname ? data[column.fieldname] : value;
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "label" && data && data.row_type === "Item") {
			return `<span class="text-primary bold">${value}</span>`;
		}
		if (["opening_qty", "opening_amount"].includes(column.fieldname) && raw_value > 0) {
			return `<span class="text-success">${value}</span>`;
		}

		if (["available_qty"].includes(column.fieldname) && raw_value > 0) {
			return `<span class="text-info">${value}</span>`;
		}

		if (["Float", "Currency", "Int", "Percent"].includes(column.fieldtype) && raw_value < 0) {
			return `<span class="text-danger">${value}</span>`;
		}
		return value;
	},
};
