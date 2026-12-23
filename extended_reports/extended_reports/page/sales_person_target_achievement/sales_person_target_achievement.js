frappe.pages["sales-person-target-achievement"].on_page_load = function (wrapper) {
	new SalesPersonTargetAchievementPage(wrapper);
};

class SalesPersonTargetAchievementPage {
	constructor(wrapper) {
		this.page = frappe.ui.make_app_page({
			parent: wrapper,
			title: __("Sales Person Target Achievement"),
			single_column: true,
		});

		this.filters = {
			period_type: "Yearly",
			fiscal_year: null,
			sales_person: null,
			measure_by: "Quantity",
			hierarchy_sum: "Include Own + Children",
		};

		this.fake_summary_values = {
			lead: 12,
			opportunity: 8,
			quotation: 5,
			sales_order: 3,
			sales_invoice: 2,
		};

		this.fake_sales_person_metric_values = {
			lead: 4,
			opportunity: 3,
			quotation: 2,
			sales_order: 1,
			sales_invoice: 1,
		};

		this.target_details = [];
		this.last_target_response = null;
		this.sales_person_charts = {};
		this.chartjs_loading = null;

		this.make();
	}

	make() {
		const html = frappe.render_template("sales_person_target_achievement", {});
		$(html).appendTo(this.page.main);

		// Use the custom filter card layout instead of the default page form row.
		if (this.page.page_form) {
			this.page.page_form.hide();
		}

		this.setup_filters();
		this.setup_summary_cards();
		this.setup_actions();
		this.render_sales_person_section();

		console.log("[SPTA] Page initialized", {
			filters: this.get_filters(),
			summary_cards: this.fake_summary_values,
		});
	}

	setup_filters() {
		const $periodType = this.page.main.find("#sptaPeriodTypeFieldMount");
		const $fiscalYear = this.page.main.find("#sptaFiscalYearFieldMount");
		const $salesPerson = this.page.main.find("#sptaSalesPersonFieldMount");
		const $measureBy = this.page.main.find("#sptaMeasureByFieldMount");

		this.period_type_control = frappe.ui.form.make_control({
			parent: $periodType,
			df: {
				fieldtype: "Select",
				fieldname: "period_type",
				label: __("Period Type"),
				options: ["Yearly", "Semester", "Quarterly", "Monthly"].join("\n"),
				default: "Yearly",
				reqd: 1,
				change: () => {
					const value = this.period_type_control.get_value() || "Yearly";
					if (value === this.filters.period_type) {
						return;
					}
					this.filters.period_type = value;
					console.log("[SPTA] Filter changed: period_type", this.filters.period_type);
					this.fetch_target_details();
					this.render_sales_person_section(this.last_target_response);
				},
			},
			render_input: true,
		});

		const currentYear = String(new Date().getFullYear());

		this.fiscal_year_control = frappe.ui.form.make_control({
			parent: $fiscalYear,
			df: {
				fieldtype: "Link",
				fieldname: "fiscal_year",
				label: __("Fiscal Year"),
				options: "Fiscal Year",
				placeholder: __("Select Fiscal Year"),
				default: currentYear,
				reqd: 1,
				change: () => {
					const value = (this.fiscal_year_control.get_value() || "").trim() || null;
					this.update_link_btn_visibility(this.fiscal_year_control);
					if (value === this.filters.fiscal_year) {
						return;
					}
					this.filters.fiscal_year = value;
					console.log("[SPTA] Filter changed: fiscal_year", this.filters.fiscal_year);
					this.fetch_target_details();
					this.render_sales_person_section();
				},
			},
			render_input: true,
		});

		this.sales_person_control = frappe.ui.form.make_control({
			parent: $salesPerson,
			df: {
				fieldtype: "Link",
				fieldname: "sales_person",
				label: __("Sales Person"),
				options: "Sales Person",
				placeholder: __("Select Sales Person (Optional)"),
				change: () => {
					const value = (this.sales_person_control.get_value() || "").trim() || null;
					this.update_link_btn_visibility(this.sales_person_control);
					if (value === this.filters.sales_person) {
						return;
					}
					this.filters.sales_person = value;
					console.log("[SPTA] Filter changed: sales_person", this.filters.sales_person);
					this.fetch_target_details();
					this.render_sales_person_section();
				},
			},
			render_input: true,
		});

		this.measure_by_control = frappe.ui.form.make_control({
			parent: $measureBy,
			df: {
				fieldtype: "Select",
				fieldname: "measure_by",
				label: __("Measure By"),
				options: ["Quantity", "Amount"].join("\n"),
				default: "Quantity",
				reqd: 1,
				change: () => {
					const value = this.measure_by_control.get_value() || "Quantity";
					if (value === this.filters.measure_by) {
						return;
					}
					this.filters.measure_by = value;
					console.log("[SPTA] Filter changed: measure_by", this.filters.measure_by);
					this.fetch_target_details();
					this.render_sales_person_section();
				},
			},
			render_input: true,
		});

		this.hierarchy_sum_control = frappe.ui.form.make_control({
			parent: this.page.main.find("#sptaHierarchySumFieldMount"),
			df: {
				fieldtype: "Select",
				fieldname: "hierarchy_sum",
				label: __("Hierarchy Sum"),
				options: ["Include Own + Children", "Children Only", "Own Only"].join("\n"),
				default: "Include Own + Children",
				reqd: 1,
				change: () => {
					const value = this.hierarchy_sum_control.get_value() || "Include Own + Children";
					if (value === this.filters.hierarchy_sum) {
						return;
					}
					this.filters.hierarchy_sum = value;
					console.log("[SPTA] Filter changed: hierarchy_sum", this.filters.hierarchy_sum);
					this.fetch_target_details();
					this.render_sales_person_section(this.last_target_response);
				},
			},
			render_input: true,
		});

		this.normalize_control_layout(this.period_type_control);
		this.normalize_control_layout(this.fiscal_year_control);
		this.normalize_control_layout(this.sales_person_control);
		this.normalize_control_layout(this.measure_by_control);
		this.normalize_control_layout(this.hierarchy_sum_control);

		this.bind_link_control(this.fiscal_year_control, "fiscal_year");
		this.bind_link_control(this.sales_person_control, "sales_person");

		// Ensure defaults are reflected in internal state immediately.
		const defaultFiscalYear = String(new Date().getFullYear());
		this.filters.fiscal_year = defaultFiscalYear;

		this.period_type_control.set_value("Yearly");
		this.measure_by_control.set_value("Quantity");
		this.hierarchy_sum_control.set_value("Include Own + Children");
		this.fiscal_year_control.set_value(defaultFiscalYear);
		this.update_link_btn_visibility(this.fiscal_year_control);

		// Ensure initial data load happens once for the default fiscal year.
		this.fetch_target_details();
		this.render_sales_person_section();
	}

	bind_link_control(control, fieldname) {
		if (!control) {
			return;
		}

		if (control.$input) {
			control.$input.on("input change blur", () => {
				this.update_link_btn_visibility(control);
			});
		}

		if (control.$wrapper) {
			control.$wrapper.on("click", ".btn-clear", (e) => {
				e.preventDefault();
				setTimeout(() => {
					control.set_value("");
					this.update_link_btn_visibility(control);

					const value = (control.get_value() || "").trim() || null;
					if (value !== this.filters[fieldname]) {
						this.filters[fieldname] = value;
						console.log(`[SPTA] Filter changed: ${fieldname}`, this.filters[fieldname]);
						this.fetch_target_details();
						this.render_sales_person_section();
					}
				}, 50);
			});
		}

		this.update_link_btn_visibility(control);
	}

	update_link_btn_visibility(control) {
		if (!control || !control.$wrapper) {
			return;
		}

		const value = (control.get_value() || "").trim();
		const $linkField = control.$wrapper.find(".link-field");
		if (!$linkField.length) {
			return;
		}

		let $linkBtn = control.$wrapper.find(".link-btn");
		if ($linkBtn.length === 0) {
			$linkBtn = $(`
				<span class="link-btn">
					<a class="btn-clear" style="display: inline-block;" title="${__("Clear Link")}">
						${frappe.utils.icon("close", "xs", "es-icon")}
					</a>
					<a class="btn-open" tabIndex="-1" style="display: inline-block;" title="${__("Open Link")}">
						${frappe.utils.icon("arrow-right", "xs")}
					</a>
				</span>
			`).appendTo($linkField);
		}

		if (value) {
			$linkField.addClass("has-value");
			$linkBtn.attr("style", "display: inline-flex !important;");

			const options = control.get_options ? control.get_options() : (control.df ? control.df.options : null);
			if (options) {
				const href = frappe.utils.get_form_link(options, value);
				$linkBtn.find(".btn-open").attr("href", href);
			}
		} else {
			$linkField.removeClass("has-value");
			$linkBtn.attr("style", "display: none !important;");
			$linkBtn.find(".btn-open").removeAttr("href");
		}
	}

	normalize_control_layout(control) {
		if (!control || !control.$wrapper) {
			return;
		}

		control.$wrapper.removeClass("col-md-2 col-md-3 col-md-4 col-sm-6 col-xs-12");
	}

	setup_summary_cards() {
		this.summary_cards = {
			lead: { label: __("Lead"), value: 0, selector: "#sptaCardLeadTotal" },
			opportunity: { label: __("Opportunity"), value: 0, selector: "#sptaCardOpportunityTotal" },
			quotation: { label: __("Quotation"), value: 0, selector: "#sptaCardQuotationTotal" },
			sales_order: { label: __("Sales Order"), value: 0, selector: "#sptaCardSalesOrderTotal" },
			sales_invoice: { label: __("Sales Invoice"), value: 0, selector: "#sptaCardSalesInvoiceTotal" },
		};

		// Real counts are loaded via get_summary_counts() (fetch_target_details triggers it).
		this.render_summary_cards(this.get_summary_values());
	}

	render_summary_cards(values = {}) {
		Object.keys(this.summary_cards).forEach((key) => {
			const card = this.summary_cards[key];
			const value = Object.prototype.hasOwnProperty.call(values, key) ? values[key] : card.value;
			card.value = value;

			const $value = this.page.main.find(card.selector);
			if ($value.length) {
				$value.text(value == null ? "0" : String(value));
			}
		});

		console.log("[SPTA] Summary cards rendered", this.get_summary_values());
	}

	render_sales_person_section(response = null) {
		const $container = this.page.main.find("#sptaSalesPersonCards");
		if (!$container.length) {
			return;
		}

		const filters = this.get_filters();
		if (!filters.fiscal_year) {
			this.destroy_sales_person_charts();
			$container.html(`<div class="spta-empty-state" id="sptaSalesPersonEmptyState">${__("Select a Fiscal Year to view details.")}</div>`);
			console.log("[SPTA] Sales person section cleared (no fiscal year selected)");
			return;
		}

		const source = response || this.last_target_response || {};
		let salesPersons = Array.isArray(source.sales_persons) ? source.sales_persons : [];

		if (filters.sales_person) {
			if (!salesPersons.length) {
				salesPersons = [{
					sales_person: filters.sales_person,
					sales_person_name: (source.sales_person_name || filters.sales_person),
					targets: source.targets || [],
					chart: source.chart || null,
				}];
			}
		} else if (!salesPersons.length && source.sales_person) {
			// Fallback for single-person response shape.
			salesPersons = [{
				sales_person: source.sales_person,
				sales_person_name: source.sales_person_name || source.sales_person,
				targets: source.targets || [],
				chart: source.chart || null,
			}];
		}

		if (!salesPersons.length) {
			this.destroy_sales_person_charts();
			$container.html(`<div class="spta-empty-state" id="sptaSalesPersonEmptyState">${__("No target details found for the selected Fiscal Year.")}</div>`);
			console.log("[SPTA] Sales person section empty (no matching rows)", { filters, response: source });
			return;
		}

		this.destroy_sales_person_charts();
		const cardsHtml = salesPersons.map((sp) => this.get_sales_person_card_html(sp, filters)).join("");
		$container.html(cardsHtml);
		this.render_sales_person_charts(salesPersons);

		console.log("[SPTA] Sales person section rendered", {
			filters,
			count: salesPersons.length,
			sales_persons: salesPersons.map((sp) => sp.sales_person),
		});
	}

	get_sales_person_card_html(salesPerson, filters) {
		const salesPersonName = salesPerson.sales_person_name || salesPerson.sales_person || __("Unknown Sales Person");
		const baseId = this.get_sales_person_chart_base_id(salesPerson.sales_person || salesPersonName);
		const isGroup = !!salesPerson.is_group;
		const metaParts = [];
		metaParts.push(`${__("Fiscal Year")}: ${filters.fiscal_year || "-"}`);
		metaParts.push(`${__("Measure By")}: ${filters.measure_by}`);
		metaParts.push(`${__("Period Type")}: ${filters.period_type}`);

		const allItems = [
			{ key: "lead", label: __("Lead") },
			{ key: "opportunity", label: __("Opportunity") },
			{ key: "quotation", label: __("Quotation") },
			{ key: "sales_order", label: __("Sales Order") },
			{ key: "sales_invoice", label: __("Sales Invoice") },
		];
		const items = filters.measure_by === "Quantity"
			? allItems.filter((i) => ["lead", "opportunity"].includes(i.key))
			: allItems.filter((i) => ["quotation", "sales_order", "sales_invoice"].includes(i.key));

		const itemCards = items.map((item) => {
			const canvasId = `${baseId}-${item.key}`;
			return `
				<div class="spta-period-chart-card">
					<div class="spta-period-chart-title">${frappe.utils.escape_html(item.label)}</div>
					<div class="spta-sales-person-chart-wrap">
						<canvas id="${frappe.utils.escape_html(canvasId)}" height="120"></canvas>
					</div>
				</div>
			`;
		}).join("");

		return `
			<div class="spta-sales-person-card" data-sales-person="${frappe.utils.escape_html(salesPerson.sales_person || "")}">
				<div class="spta-sales-person-card-header">
					<div>
						<div class="spta-sales-person-name">
							<span>${frappe.utils.escape_html(salesPersonName)}</span>
							${isGroup ? `<span class="spta-group-badge">${frappe.utils.escape_html(__("Group"))}</span>` : ""}
						</div>
						<div class="spta-sales-person-meta">${frappe.utils.escape_html(metaParts.join(" | "))}</div>
					</div>
				</div>
				<div class="spta-period-chart-grid">
					${itemCards}
				</div>
			</div>
		`;
	}

	get_sales_person_chart_base_id(name) {
		const slug = String(name || "unknown").toLowerCase().replace(/[^a-z0-9]+/g, "-");
		return `spta-chart-${slug}`;
	}

	get_sales_person_metric_values(salesPerson = null) {
		const values = {
			lead: 0,
			opportunity: 0,
			quotation: 0,
			sales_order: 0,
			sales_invoice: 0,
		};

		const targets = (salesPerson && Array.isArray(salesPerson.targets)) ? salesPerson.targets : [];
		const measureBy = this.get_filters().measure_by;

		targets.forEach((row) => {
			const key = this.normalize_item_group_key(row.item_group);
			if (!key || !Object.prototype.hasOwnProperty.call(values, key)) {
				return;
			}

			const amount = row.target__amount ?? row.target_amount ?? 0;
			const qty = row.target_qty ?? 0;
			values[key] = measureBy === "Quantity" ? qty : amount;
		});

		return values;
	}

	normalize_item_group_key(itemGroup) {
		const value = String(itemGroup || "").trim().toLowerCase();
		const map = {
			"lead": "lead",
			"opportunity": "opportunity",
			"quotation": "quotation",
			"sales order": "sales_order",
			"sales_order": "sales_order",
			"sales invoice": "sales_invoice",
			"sales_invoice": "sales_invoice",
		};
		return map[value] || null;
	}

	setup_actions() {
		this.page.set_primary_action(__("Refresh"), () => this.refresh_page());

		this.page.add_inner_button(__("User Guideline"), () => {
			frappe.call({
				method: "extended_reports.extended_reports.page.sales_person_target_achievement.api.get_guideline",
				freeze: true,
				freeze_message: __("Loading guideline..."),
				callback: (r) => {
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
					dialog.fields_dict.guideline.$wrapper.html(r.message);
					dialog.show();
				},
			});
		});
	}

	refresh_page() {
		console.log("[SPTA] Refresh button clicked");
		console.log("[SPTA] Current filters before refresh trigger", this.get_filters());

		this.render_sales_person_section(this.last_target_response);
		this.trigger_filter_events();
		this.fetch_target_details();

		console.log("[SPTA] Refresh complete", {
			filters: this.get_filters(),
			summary_cards: this.get_summary_values(),
		});

		frappe.show_alert({
			message: __("Page refreshed (debug mode)"),
			indicator: "green",
		});
	}

	async load_chartjs() {
		if (window.Chart) {
			return window.Chart;
		}

		if (this.chartjs_loading) {
			return this.chartjs_loading;
		}

		this.chartjs_loading = new Promise((resolve, reject) => {
			const existing = document.querySelector('script[data-spta-chartjs="1"]');
			if (existing) {
				existing.addEventListener("load", () => resolve(window.Chart));
				existing.addEventListener("error", reject);
				return;
			}

			const script = document.createElement("script");
			script.src = "https://cdn.jsdelivr.net/npm/chart.js";
			script.async = true;
			script.dataset.sptaChartjs = "1";
			script.onload = () => resolve(window.Chart);
			script.onerror = (err) => reject(err);
			document.head.appendChild(script);
		}).catch((err) => {
			this.chartjs_loading = null;
			throw err;
		});

		return this.chartjs_loading;
	}

	get_default_chart_labels(periodType) {
		if (periodType === "Monthly") return ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
		if (periodType === "Quarterly") return ["Q1", "Q2", "Q3", "Q4"];
		if (periodType === "Semester") return ["S1", "S2"];
		return ["Year"];
	}

	get_empty_chart_datasets(labels) {
		const groups = [
			{ label: "Lead", key: "lead" },
			{ label: "Opportunity", key: "opportunity" },
			{ label: "Quotation", key: "quotation" },
			{ label: "Sales Order", key: "sales_order" },
			{ label: "Sales Invoice", key: "sales_invoice" },
		];
		return groups.map((g) => ({ ...g, data: labels.map(() => 0) }));
	}

	destroy_sales_person_charts() {
		Object.values(this.sales_person_charts || {}).forEach((chart) => {
			if (chart && typeof chart.destroy === "function") {
				chart.destroy();
			}
		});
		this.sales_person_charts = {};
	}

	async render_sales_person_charts(salesPersons) {
		try {
			await this.load_chartjs();
		} catch (err) {
			console.error("[SPTA] Chart.js failed to load", err);
			return;
		}

		const filters = this.get_filters();
		const periodType = filters.period_type || "Yearly";
		const allItems = [
			{ key: "lead", label: __("Lead") },
			{ key: "opportunity", label: __("Opportunity") },
			{ key: "quotation", label: __("Quotation") },
			{ key: "sales_order", label: __("Sales Order") },
			{ key: "sales_invoice", label: __("Sales Invoice") },
		];
		const items = filters.measure_by === "Quantity"
			? allItems.filter((i) => ["lead", "opportunity"].includes(i.key))
			: allItems.filter((i) => ["quotation", "sales_order", "sales_invoice"].includes(i.key));

		(salesPersons || []).forEach((sp) => {
			const baseId = this.get_sales_person_chart_base_id(sp.sales_person || sp.sales_person_name);
			const charts = sp.charts || {};
			const chartData = charts[periodType.toLowerCase()] || sp.chart || {};
			const labels = chartData.labels || this.get_default_chart_labels(periodType);
			const allDatasets = chartData.datasets || this.get_empty_chart_datasets(labels);

			const actualDatasets = chartData.actual_datasets || [];
			items.forEach((item) => {
				const id = `${baseId}-${item.key}`;
				const canvas = this.page.main.find(`#${CSS.escape(id)}`).get(0);
				if (!canvas || !window.Chart) {
					return;
				}

				const targetDs = allDatasets.find((d) => (d.key || "").toLowerCase() === item.key) || {
					label: item.label,
					key: item.key,
					data: labels.map(() => 0),
				};
				const actualDs = actualDatasets.find((d) => (d.key || "").toLowerCase() === item.key) || {
					label: item.label,
					key: item.key,
					data: labels.map(() => 0),
				};

				const targetColors = { bg: "#03045e", border: "#03045e" };
				const actualColors = { bg: "#d90429", border: "#d90429" };

				this.sales_person_charts[id] = new window.Chart(canvas.getContext("2d"), {
					type: "bar",
					data: {
						labels,
						datasets: [
							{
								label: __("Target"),
								data: targetDs.data || labels.map(() => 0),
								backgroundColor: targetColors.bg,
								borderColor: targetColors.border,
								borderWidth: 1,
							},
							{
								label: __("Actual"),
								data: actualDs.data || labels.map(() => 0),
								backgroundColor: actualColors.bg,
								borderColor: actualColors.border,
								borderWidth: 1,
							},
						],
					},
					options: {
						responsive: true,
						maintainAspectRatio: false,
						plugins: {
							legend: { display: true, position: "bottom" },
							tooltip: {
								mode: "index",
								intersect: false,
								callbacks: {
									label: (context) => {
										const label = context.dataset.label || "";
										const value = context.parsed.y ?? 0;
										const isAmount = this.is_amount_item(item.key);
										const formatted = isAmount ? format_currency(value) : format_number(value);

										// Show percentage on Actual line: Actual / Target * 100
										if (label === __("Actual")) {
											const datasets = context.chart?.data?.datasets || [];
											const targetDs = datasets.find((ds) => ds.label === __("Target"));
											const targetValue = targetDs?.data?.[context.dataIndex] ?? 0;
											let pctLabel = "(N/A)";
											if (value && targetValue) {
												const pct = (flt(value) / flt(targetValue)) * 100;
												const pctFormatted = String(frappe.format(pct, { fieldtype: "Percent" }) || "").replace(/<[^>]*>/g, "").trim();
												pctLabel = `(${pctFormatted})`;
											} else if (!value) {
												pctLabel = "(N/A)";
											}
											return `${label}: ${formatted} ${pctLabel}`;
										}

										return `${label}: ${formatted}`;
									},
								},
							},
						},
						scales: {
							x: { stacked: false },
							y: {
								stacked: false,
								beginAtZero: true,
								ticks: {
									callback: (value) => {
										const isAmount = this.is_amount_item(item.key);
										return isAmount ? format_currency(value) : format_number(value);
									},
								},
							},
						},
					},
				});
			});
		});
	}

	get_chart_color(key) {
		const colors = {
			lead: { bg: "rgba(59, 130, 246, 0.7)", border: "rgba(59, 130, 246, 1)" },
			opportunity: { bg: "rgba(245, 158, 11, 0.7)", border: "rgba(245, 158, 11, 1)" },
			quotation: { bg: "rgba(16, 185, 129, 0.7)", border: "rgba(16, 185, 129, 1)" },
			sales_order: { bg: "rgba(99, 102, 241, 0.7)", border: "rgba(99, 102, 241, 1)" },
			sales_invoice: { bg: "rgba(239, 68, 68, 0.7)", border: "rgba(239, 68, 68, 1)" },
		};
		return colors[String(key || "").toLowerCase().replace(/\s+/g, "_")] || { bg: "rgba(107, 114, 128, 0.7)", border: "rgba(107, 114, 128, 1)" };
	}

	get_actual_chart_color() {
		return { bg: "rgba(34, 197, 94, 0.7)", border: "rgba(34, 197, 94, 1)" };
	}

	is_amount_item(key) {
		// Lead/Opportunity actuals are record counts; others are grand_total amounts.
		const k = String(key || "").toLowerCase();
		return !["lead", "opportunity"].includes(k);
	}

	fetch_summary_counts() {
		const filters = this.get_filters();

		if (!filters.fiscal_year) {
			this.render_summary_cards(_emptyCounts());
			console.log("[SPTA] Skipping summary counts fetch: Fiscal Year is required", filters);
			return;
		}

		function _emptyCounts() {
			return { lead: 0, opportunity: 0, quotation: 0, sales_order: 0, sales_invoice: 0 };
		}

		console.log("[SPTA] Fetching summary counts", filters);

		frappe.call({
			method: "extended_reports.extended_reports.page.sales_person_target_achievement.api.get_summary_counts",
			args: {
				sales_person: filters.sales_person,
				fiscal_year: filters.fiscal_year,
			},
			callback: (r) => {
				const response = r.message || {};
				const counts = response.counts || _emptyCounts();
				this.render_summary_cards(counts);
				console.log("[SPTA] Summary counts API response", response);
			},
			error: (err) => {
				console.error("[SPTA] Failed to fetch summary counts", err);
				this.render_summary_cards(_emptyCounts());
			},
		});
	}

	fetch_target_details() {
		const filters = this.get_filters();
		this.fetch_summary_counts();

		if (!filters.fiscal_year) {
			this.target_details = [];
			this.last_target_response = null;
			console.log("[SPTA] Skipping target fetch: Fiscal Year is required", filters);
			this.render_sales_person_section();
			return;
		}

		console.log("[SPTA] Fetching Sales Person Target Details", filters);

		frappe.call({
			method: "extended_reports.extended_reports.page.sales_person_target_achievement.api.get_sales_person_target_details",
			args: {
				sales_person: filters.sales_person,
				fiscal_year: filters.fiscal_year,
				measure_by: filters.measure_by,
				period_type: filters.period_type,
				hierarchy_sum: filters.hierarchy_sum,
			},
			callback: (r) => {
				const response = r.message || {};
				this.last_target_response = response;
				this.target_details = response.targets || [];

				console.log("[SPTA] Target details API response", response);
				console.log("[SPTA] Measure By:", response.measure_by);
				console.log("[SPTA] Target field used:", response.target_field);

				(this.target_details || []).forEach((row, index) => {
					const targetAmount = row.target__amount ?? row.target_amount ?? 0;
					const selectedValue = filters.measure_by === "Quantity" ? row.target_qty : targetAmount;
					console.log(`[SPTA] Target row #${index + 1}`, {
						sales_person: row.sales_person,
						item_group: row.item_group,
						fiscal_year: row.fiscal_year,
						target_qty: row.target_qty,
						target__amount: targetAmount,
						selected_measure_by: filters.measure_by,
						selected_target_value: selectedValue,
					});
				});

				// Render selected sales person card(s) (placeholder metrics for now).
				this.render_sales_person_section(response);
			},
			error: (err) => {
				console.error("[SPTA] Failed to fetch target details", err);
				// Keep UI responsive with selected filter value even if API fails.
				this.render_sales_person_section();
			},
		});
	}

	trigger_filter_events() {
		const controls = [
			{ name: "period_type", control: this.period_type_control },
			{ name: "fiscal_year", control: this.fiscal_year_control },
			{ name: "sales_person", control: this.sales_person_control },
			{ name: "measure_by", control: this.measure_by_control },
			{ name: "hierarchy_sum", control: this.hierarchy_sum_control },
		];

		console.log("[SPTA] Triggering filter events for debug");

		controls.forEach(({ name, control }) => {
			if (!control) {
				console.log("[SPTA] Skip trigger (missing control):", name);
				return;
			}

			const value = control.get_value ? control.get_value() : null;
			console.log("[SPTA] Triggering field event:", name, value);

			// Trigger the control's change handler for debug/refresh flows.
			// The handler guards against no-op value changes.
			if (control.df && typeof control.df.change === "function") {
				control.df.change();
			}
		});
	}

	get_summary_values() {
		return Object.keys(this.summary_cards || {}).reduce((acc, key) => {
			acc[key] = this.summary_cards[key].value;
			return acc;
		}, {});
	}

	get_filters() {
		return {
			period_type: this.filters.period_type,
			fiscal_year: this.filters.fiscal_year,
			sales_person: this.filters.sales_person,
			measure_by: this.filters.measure_by,
			hierarchy_sum: this.filters.hierarchy_sum,
		};
	}
}
