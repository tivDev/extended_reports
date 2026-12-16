frappe.pages["report-access-diagnostic"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Report Access Diagnostic"),
		single_column: true,
	});

	wrapper.report_access_diagnostic = new ReportAccessDiagnostic(page, wrapper);
};

class ReportAccessDiagnostic {
	constructor(page, wrapper) {
		this.page = page;
		this.wrapper = $(wrapper);
		this.make_fields();
		this.make_action();
		this.make_result_area();
	}

	make_fields() {
		this.report_field = this.page.add_field({
			label: __("Report"),
			fieldname: "report",
			fieldtype: "Link",
			options: "Report",
			reqd: 1,
			change: () => this.maybe_run_diagnosis(),
		});

		this.user_field = this.page.add_field({
			label: __("User"),
			fieldname: "user",
			fieldtype: "Link",
			options: "User",
			reqd: 1,
			change: () => this.maybe_run_diagnosis(),
		});
	}

	make_action() {
		this.page.set_primary_action(__("Refresh"), () => this.run_diagnosis());
		this.toggle_refresh();
	}

	toggle_refresh() {
		const ready = !!(this.report_field.get_value() && this.user_field.get_value());
		if (this.page.btn_primary) {
			this.page.btn_primary.toggle(ready);
		}
	}

	maybe_run_diagnosis() {
		const report = this.report_field.get_value();
		const user = this.user_field.get_value();
		this.toggle_refresh();
		if (report && user) {
			this.clear_result();
			this.run_diagnosis();
		} else {
			this.render_placeholder();
		}
	}

	make_result_area() {
		this.$result = $('<div class="report-access-diagnostic-result" style="margin-top: 16px;"></div>');
		this.page.main.append(this.$result);
		this.render_placeholder();
	}

	clear_result() {
		this.$result.empty();
	}

	render_placeholder() {
		this.$result.html(`
			<div class="frappe-card" style="height: 70vh; display: flex; align-items: center; justify-content: center; color: var(--text-muted);">
				${__("Please select filter")}
			</div>
		`);
	}

	async run_diagnosis() {
		const report = this.report_field.get_value();
		const user = this.user_field.get_value();

		if (!report || !user) {
			this.render_placeholder();
			return;
		}

		frappe.dom.freeze(__("Checking access..."));
		try {
			const r = await frappe.call({
				method: "extended_reports.extended_reports.page.report_access_diagnostic.report_access_diagnostic.diagnose",
				args: { report, user },
			});
			this.render_result(r.message);
		} finally {
			frappe.dom.unfreeze();
		}
	}

	render_result(data) {
		if (!data) {
			this.$result.html(`<div class="text-muted">${__("No result.")}</div>`);
			return;
		}

		const statusColor = data.can_view ? "green" : "red";
		const statusLabel = data.can_view ? __("CAN VIEW") : __("CANNOT VIEW");

		const rows = (data.checks || [])
			.map((c) => {
				const badge = this.badge(c.status);
				return `
					<tr>
						<td style="width: 28%; font-weight: 500;">${frappe.utils.escape_html(c.label || "")}</td>
						<td style="width: 12%;">${badge}</td>
						<td>${frappe.utils.escape_html(c.detail || "")}</td>
					</tr>`;
			})
			.join("");

		this.$result.html(`
			<div class="frappe-card" style="padding: 16px;">
				<div style="display:flex; align-items:center; gap: 12px; margin-bottom: 12px;">
					<span class="indicator-pill ${statusColor}">${statusLabel}</span>
					<span style="font-size: 13px; color: var(--text-muted);">
						${frappe.utils.escape_html(data.report || "")} &mdash; ${frappe.utils.escape_html(data.user || "")}
					</span>
				</div>
				<div style="margin-bottom: 14px; font-size: 14px;">
					<strong>${__("Reason:")}</strong> ${frappe.utils.escape_html(data.reason || "")}
				</div>
				<div class="table-responsive">
					<table class="table table-bordered table-sm" style="margin-bottom: 0;">
						<thead>
							<tr>
								<th>${__("Check")}</th>
								<th>${__("Status")}</th>
								<th>${__("Detail")}</th>
							</tr>
						</thead>
						<tbody>${rows}</tbody>
					</table>
				</div>
			</div>
		`);
	}

	badge(status) {
		const map = {
			Pass: "green",
			Fail: "red",
			Warn: "orange",
			Info: "blue",
		};
		const color = map[status] || "gray";
		const label = __(status || "Info");
		return `<span class="indicator-pill ${color}">${frappe.utils.escape_html(label)}</span>`;
	}
}
