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

		report._spta_chart = null;
		setup_spta_chart_override(report);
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

function setup_spta_chart_override(report) {
	if (report._spta_chart_override_installed) return;
	report._spta_chart_override_installed = true;

	const original_render_chart = report.render_chart.bind(report);
	report.render_chart = function (options) {
		// Keep chart options for reference, but render with Chart.js for custom tooltip (%).
		report.chart_options = options;
		render_spta_chart(report, options).catch((e) => {
			console.error("[SPTA Report] custom chart failed, falling back to default", e);
			try {
				original_render_chart(options);
			} catch (err) {
				console.error("[SPTA Report] fallback chart failed", err);
			}
		});
	};
}

async function render_spta_chart(report, options) {
	options = options || report.chart_options || report.chart;
	const chart_data = options && options.data;
	if (!chart_data || !chart_data.labels || !chart_data.datasets) {
		if (report.$chart) {
			report.$chart.empty().hide();
		}
		return;
	}

	if (!report.$chart || !report.$chart.length) return;

	report.$chart.show().empty();
	const $wrap = $('<div class="spta-custom-chart-wrap" style="padding:8px 0;"><div style="height:320px;"><canvas></canvas></div></div>');
	report.$chart.append($wrap);

	const canvas = $wrap.find("canvas").get(0);
	if (!canvas || typeof Chart === "undefined") return;

	const labels = chart_data.labels || [];
	const srcDatasets = chart_data.datasets || [];
	const colors = options.colors || [];
	const is_currency = (report.get_values && report.get_values().measure_by === "Amount");

	const datasets = srcDatasets.map((ds, idx) => {
		const color = colors[idx] || (String(ds.name || "").includes("Actual") ? "#d90429" : "#03045e");
		return {
			label: ds.name || "",
			data: (ds.values || ds.data || []).map(v => Number(v || 0)),
			backgroundColor: color,
			borderColor: color,
			borderWidth: 1,
			borderRadius: 3,
		};
	});

	if (report._spta_chart) {
		report._spta_chart.destroy();
		report._spta_chart = null;
	}

	report._spta_chart = new Chart(canvas.getContext("2d"), {
		type: "bar",
		data: { labels, datasets },
		options: {
			responsive: true,
			maintainAspectRatio: false,
			interaction: { mode: "index", intersect: false },
			plugins: {
				legend: { position: "bottom" },
				tooltip: {
					callbacks: {
						label: function (context) {
							const dsLabel = context.dataset.label || "";
							const value = Number(context.raw || 0);
							const currency = (report.get_values && report.get_values().currency) || undefined;
							let rawFormatted;
							if (is_currency) {
								rawFormatted = (typeof format_currency === "function")
									? format_currency(value, currency)
									: frappe.format(value, { fieldtype: "Currency", options: currency });
							} else {
								rawFormatted = frappe.format(value, { fieldtype: "Float" });
							}
							const formatted = String(rawFormatted || "").replace(/<[^>]*>/g, "").trim();

							let pctText = "";
							if (dsLabel.toLowerCase().includes("actual")) {
								const targetName = dsLabel.replace(/Actual/i, "Target").trim();
								const targetDs = context.chart.data.datasets.find(d => (d.label || "").trim() === targetName);
								const targetVal = targetDs ? Number((targetDs.data || [])[context.dataIndex] || 0) : 0;
								if (targetVal > 0) {
									const pct = (value / targetVal) * 100;
									const pctFormatted = String(frappe.format(pct, { fieldtype: "Percent" }) || "").replace(/<[^>]*>/g, "").trim();
									pctText = ` (${pctFormatted})`;
								} else {
									pctText = " (N/A)";
								}
							}
							return `${dsLabel}: ${formatted}${pctText}`;
						}
					}
				}
			},
			scales: {
				y: {
					beginAtZero: true,
					ticks: {
						callback: function (v) {
							return is_currency ? format_currency(v) : v;
						}
					}
				}
			}
		}
	});
}
