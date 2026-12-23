frappe.pages['git-app-explorer'].on_page_load = function (wrapper) {
	new GitAppExplorer(wrapper);
};

let GitAppExplorer = Class.extend({
	init: function (wrapper) {
		this.page = frappe.ui.make_app_page({
			parent: wrapper,
			title: __('Git App Explorer'),
			single_column: true
		});

		this.apps = [];
		this.filtered_apps = [];
		this.summary = null;
		this.current_filter = 'all';
		this.current_site = (frappe.boot && frappe.boot.sitename) || (frappe.defaults && frappe.defaults.get_default('site')) || '';
		this.available_sites = [];
		this.easy_table_instance = null;

		this.make();
	},

	make: function () {
		let rendered_html = '';
		if (frappe.templates && frappe.templates['git_app_explorer']) {
			rendered_html = frappe.render_template('git_app_explorer', {});
		} else {
			rendered_html = `
				<div class="git-app-explorer-container" id="gitAppExplorerContainer">
					<div class="git-card">
						<div class="git-controls-row">
							<div class="git-inputs-group">
								<div class="filter-dropdown-wrapper site-filter-wrapper">
									<label class="control-label git-inline-label">${__('Site')}</label>
									<select class="form-control input-sm git-site-filter">
										<option value="">${__('Loading sites...')}</option>
									</select>
								</div>
								<div class="filter-dropdown-wrapper">
									<label class="control-label git-inline-label">${__('Filter')}</label>
									<select class="form-control input-sm git-status-filter">
										<option value="all">${__('All Repositories')}</option>
										<option value="clean">${__('Clean Working Tree')}</option>
										<option value="dirty">${__('Uncommitted Changes')}</option>
										<option value="installed">${__('Installed on Site')}</option>
										<option value="custom">${__('Custom Apps Only')}</option>
									</select>
								</div>
							</div>
							<div class="git-presets-group">
								<span class="preset-label">${__('Quick Filters:')}</span>
								<div class="preset-buttons">
									<span class="preset-pill active" data-filter="all">${__('All')}</span>
									<span class="preset-pill" data-filter="custom">${__('Custom')}</span>
									<span class="preset-pill" data-filter="dirty">${__('Changes')}</span>
									<span class="preset-pill" data-filter="installed">${__('Installed')}</span>
								</div>
								<button class="btn btn-default btn-sm btn-copy-all-git" title="${__('Copy bench get-app and install-app commands for filtered apps')}">
									<i class="fa fa-copy"></i> ${__('Copy Get Apps and Installation')}
								</button>
								<button class="btn btn-default btn-sm btn-refresh-git" title="${__('Reload Git Status')}">
									<i class="fa fa-refresh"></i> ${__('Refresh')}
								</button>
							</div>
						</div>
						<div class="git-summary-row">
							<div class="summary-left">
								<div class="git-meta-badges">
									<span class="badge-tag badge-tag-total" id="badgeTotalApps">-- Apps</span>
									<span class="badge-tag badge-tag-repo" id="badgeTotalRepos">-- Git Repos</span>
									<span class="badge-tag badge-tag-clean" id="badgeCleanRepos">-- Clean</span>
									<span class="badge-tag badge-tag-dirty" id="badgeDirtyRepos">-- Changes</span>
									<span class="badge-tag badge-tag-site" id="badgeSiteApps">Site: --</span>
								</div>
							</div>
							<div class="summary-right">
								<div class="git-legend">
									<span class="legend-item"><span class="legend-dot dot-clean"></span> ${__('Clean')}</span>
									<span class="legend-item"><span class="legend-dot dot-dirty"></span> ${__('Modified')}</span>
									<span class="legend-item"><span class="legend-dot dot-installed"></span> ${__('Installed')}</span>
								</div>
							</div>
						</div>
					</div>
					<div class="git-app-table-mount">
						<div class="git-skeleton-box"></div>
					</div>
				</div>
			`;
		}

		$(rendered_html).appendTo(this.page.main);

		if (this.page.page_form) {
			this.page.page_form.hide();
		}

		this.setup_events();
		this.load_data();
	},

	setup_events: function () {
		const self = this;
		const $container = this.page.main;

		// Site filter dropdown
		$container.on('change', '.git-site-filter', function () {
			self.current_site = $(this).val();
			self.load_data();
		});

		// Status filter dropdown
		$container.on('change', '.git-status-filter', function () {
			self.current_filter = $(this).val();
			$container.find('.preset-pill').removeClass('active');
			$container.find(`.preset-pill[data-filter="${self.current_filter}"]`).addClass('active');
			self.apply_filter();
		});

		// Quick preset pills
		$container.on('click', '.preset-pill', function () {
			const filter = $(this).data('filter');
			self.current_filter = filter;
			$container.find('.preset-pill').removeClass('active');
			$(this).addClass('active');
			$container.find('.git-status-filter').val(filter);
			self.apply_filter();
		});

		// Refresh button
		$container.on('click', '.btn-refresh-git', function () {
			const $btn = $(this);
			$btn.find('i').addClass('fa-spin');
			self.load_data(() => {
				$btn.find('i').removeClass('fa-spin');
			});
		});

		// Copy all git URLs (bench get-app commands)
		$container.on('click', '.btn-copy-all-git', function () {
			self.copy_all_git_urls();
		});

		// Delegated Copy Remote Link button
		$container.on('click', '.btn-copy-url', function (e) {
			e.stopPropagation();
			const url = $(this).data('url') || $(this).closest('.remote-box').find('.remote-url-text').text().trim();
			if (url) {
				frappe.utils.copy_to_clipboard(url);
				frappe.show_alert({
					message: __('Git link copied to clipboard'),
					indicator: 'green'
				}, 3);
			}
		});

		// Delegated View Commit Log Modal
		$container.on('click', '.btn-view-log', function (e) {
			e.stopPropagation();
			const app_name = $(this).data('app');
			self.show_commit_log_modal(app_name);
		});

		// Delegated View Diff / Status Modal
		$container.on('click', '.btn-view-diff, .status-badge.dirty', function (e) {
			e.stopPropagation();
			const app_name = $(this).data('app');
			self.show_git_diff_modal(app_name);
		});
	},

	load_data: function (callback) {
		const self = this;
		const $tableMount = this.page.main.find('.git-app-table-mount');

		frappe.call({
			method: 'extended_reports.extended_reports.page.git_app_explorer.api.get_git_apps_overview',
			args: {
				site: self.current_site || null
			},
			callback: function (r) {
				if (r && r.message) {
					self.apps = r.message.apps || [];
					self.summary = r.message.summary || {};
					self.available_sites = (self.summary.available_sites || []).slice();
					self.current_site = self.summary.selected_site || self.summary.current_site || self.current_site;
					self.update_site_options();
					self.update_summary_badges();
					self.apply_filter();
				} else {
					$tableMount.html(`
						<div class="alert alert-danger m-3">
							${__('Failed to load Git repository information.')}
						</div>
					`);
				}
				if (typeof callback === 'function') {
					callback();
				}
			},
			error: function () {
				$tableMount.html(`
					<div class="alert alert-danger m-3">
						${__('Error connecting to Git App Explorer API.')}
					</div>
				`);
				if (typeof callback === 'function') {
					callback();
				}
			}
		});
	},

	update_site_options: function () {
		const $select = this.page.main.find('.git-site-filter');
		if (!$select.length) return;

		const sites = this.available_sites && this.available_sites.length
			? this.available_sites
			: (this.current_site ? [this.current_site] : []);

		const options_html = sites.length
			? sites.map(site => `<option value="${frappe.utils.escape_html(site)}">${frappe.utils.escape_html(site)}</option>`).join('')
			: `<option value="">${__('No sites found')}</option>`;

		$select.html(options_html);
		if (this.current_site) {
			$select.val(this.current_site);
		}
	},

	update_summary_badges: function () {
		if (!this.summary) return;
		const s = this.summary;
		const site_label = s.selected_site || s.current_site || this.current_site || '-';
		this.page.main.find('#badgeTotalApps').text(`${s.total_apps || 0} ${__('Apps')}`);
		this.page.main.find('#badgeTotalRepos').text(`${s.repo_count || 0} ${__('Git Repos')}`);
		this.page.main.find('#badgeCleanRepos').text(`${s.clean_count || 0} ${__('Clean')}`);
		this.page.main.find('#badgeDirtyRepos').text(`${s.dirty_count || 0} ${__('With Changes')}`);
		this.page.main.find('#badgeSiteApps').text(`${__('Site:')} ${site_label}`);
	},

	apply_filter: function () {
		const filter = this.current_filter;

		this.filtered_apps = this.apps.filter(function (app) {
			// Preset filter
			if (filter === 'clean') {
				return app.is_repo && app.is_clean;
			} else if (filter === 'dirty') {
				return app.is_repo && !app.is_clean;
			} else if (filter === 'installed') {
				return app.is_installed;
			} else if (filter === 'rsn') {
				return app.app_name === 'rsn_app';
			} else if (filter === 'custom') {
				return !['frappe', 'erpnext', 'hrms', 'payments'].includes(app.app_name);
			}

			return true;
		});

		this.render_table();
	},

	render_table: function () {
		const $mount = this.page.main.find('.git-app-table-mount');

		// Clean up existing EasyTable instance before re-render
		if (this.easy_table_instance && typeof this.easy_table_instance.destroy === 'function') {
			try {
				this.easy_table_instance.destroy();
			} catch (e) {
				console.warn(e);
			}
			this.easy_table_instance = null;
		}

		$mount.empty();

		if (!this.filtered_apps || this.filtered_apps.length === 0) {
			$mount.html(`
				<div class="text-center text-muted p-5" style="background: var(--card-bg, #fff); border-radius: 8px; border: 1px dashed var(--border-color, #cbd5e1);">
					<i class="fa fa-folder-open-o fa-3x mb-2 text-muted" style="display:block;"></i>
					<div style="font-size: 14px; font-weight: 500;">${__('No apps match the current filter')}</div>
					<div class="text-muted" style="font-size: 12px; margin-top: 4px;">${__('Try clearing the search box or selecting "All Repositories".')}</div>
				</div>
			`);
			return;
		}

		// Prepare row records formatted for display
		const table_data = this.filtered_apps.map((app, idx) => {
			// Remote HTML
			let remote_html = '';
			if (app.remote_url) {
				let open_btn = '';
				if (app.remote_web_url) {
					open_btn = `
						<a href="${app.remote_web_url}" target="_blank" class="btn-open-url" title="${__('Open Repository in Web Browser')}">
							<i class="fa fa-external-link"></i>
						</a>
					`;
				}
				remote_html = `
					<div class="remote-box" data-value="${frappe.utils.escape_html(app.remote_url)}" title="${frappe.utils.escape_html(app.remote_url)}">
						<span class="remote-url-text" title="${frappe.utils.escape_html(app.remote_url)}">
							${frappe.utils.escape_html(app.remote_url)}
						</span>
						<div class="remote-actions">
							<button class="btn-copy-url" data-url="${frappe.utils.escape_html(app.remote_url)}" title="${__('Copy Git URL')}">
								<i class="fa fa-copy"></i>
							</button>
							${open_btn}
						</div>
					</div>
				`;
			} else {
				remote_html = `<span class="text-muted">${__('No Remote URL')}</span>`;
			}

			// Branch HTML
			let branch_html = '';
			if (app.is_repo) {
				let ab = '';
				if (app.ahead > 0 || app.behind > 0) {
					ab = `<span class="text-muted" style="font-size:10.5px; margin-left:3px;">(${app.ahead}↑ ${app.behind}↓)</span>`;
				}
				branch_html = `<span class="branch-badge"><i class="fa fa-code-fork"></i> ${frappe.utils.escape_html(app.branch)}</span>${ab}`;
			} else {
				branch_html = `<span class="text-muted">-</span>`;
			}

			// Upstream / Remote HTML
			let upstream_html = '';
			if (app.is_repo) {
				const remote_name = app.remote_name || '';
				const tracking = (app.tracking_branch && app.tracking_branch !== '-') ? app.tracking_branch : '';
				if (remote_name || tracking) {
					upstream_html = `
						<div class="upstream-box">
							${remote_name ? `<span class="remote-name-badge"><i class="fa fa-cloud"></i> ${frappe.utils.escape_html(remote_name)}</span>` : ''}
							${tracking ? `<div class="text-muted upstream-tracking" title="${frappe.utils.escape_html(tracking)}">${frappe.utils.escape_html(tracking)}</div>` : ''}
						</div>
					`;
				} else {
					upstream_html = `<span class="text-muted">-</span>`;
				}
			} else {
				upstream_html = `<span class="text-muted">-</span>`;
			}

			// Init Branch HTML (from apps.json resolution)
			let init_branch_html = '';
			if (app.init_branch) {
				init_branch_html = `<span class="branch-badge init-branch-badge" title="${__('Branch used when app was first added (apps.json)')}"><i class="fa fa-flag-o"></i> ${frappe.utils.escape_html(app.init_branch)}</span>`;
			} else {
				init_branch_html = `<span class="text-muted">-</span>`;
			}

			// Latest Commit HTML
			let commit_html = '';
			if (app.latest_commit) {
				commit_html = `
					<div class="commit-box">
						<div class="commit-msg" title="${frappe.utils.escape_html(app.latest_commit.message)}">
							<span class="commit-hash-pill">${frappe.utils.escape_html(app.latest_commit.short_hash)}</span>
							${frappe.utils.escape_html(app.latest_commit.message)}
						</div>
						<div class="commit-meta">
							${frappe.utils.escape_html(app.latest_commit.author)} · ${app.latest_commit.relative_date}
						</div>
					</div>
				`;
			} else {
				commit_html = `<span class="text-muted">-</span>`;
			}

			// Working Tree Status HTML
			let status_html = '';
			if (!app.is_repo) {
				status_html = `<span class="badge-tag" style="background:#f1f5f9; color:#94a3b8;">${__('Not Git')}</span>`;
			} else if (app.is_clean) {
				status_html = `<span class="status-badge clean"><i class="fa fa-check-circle"></i> ${__('Clean')}</span>`;
			} else {
				status_html = `
					<span class="status-badge dirty btn-view-diff" data-app="${app.app_name}" title="${__('Click to view uncommitted changes')}">
						<i class="fa fa-pencil"></i> ${app.uncommitted_count} ${__('Modified')}
					</span>
				`;
			}

			// Site Install status HTML
			let site_html = app.is_installed
				? `<span class="site-badge installed"><i class="fa fa-check" style="margin-right:2px;"></i> ${__('Installed')}</span>`
				: `<span class="site-badge not-installed">${__('Available')}</span>`;

			// Action Buttons HTML
			let actions_html = app.is_repo ? `
				<div class="action-buttons">
					<button class="action-btn btn-view-log" data-app="${app.app_name}" title="${__('View Commit Log')}">
						<i class="fa fa-history"></i> ${__('Log')}
					</button>
					<button class="action-btn btn-view-diff" data-app="${app.app_name}" title="${__('View Git Diff')}">
						<i class="fa fa-code"></i> ${__('Diff')}
					</button>
				</div>
			` : '';

			return {
				sequence_number: idx + 1,
				app_name: app.app_name,
				app_display: `
					<div class="git-app-title">
						<i class="fa fa-cube text-muted"></i>
						<span>${frappe.utils.escape_html(app.app_name)}</span>
					</div>
				`,
				app_title: `
					<div style="font-weight: 500;">${frappe.utils.escape_html(app.app_title || app.app_name)}</div>
				`,
				version_display: app.app_version
					? `<span class="text-muted" style="font-size: 12px;">v${frappe.utils.escape_html(app.app_version)}</span>`
					: `<span class="text-muted">-</span>`,
				branch_display: branch_html,
				upstream_display: upstream_html,
				init_branch_display: init_branch_html,
				remote_display: remote_html,
				commit_display: commit_html,
				status_display: status_html,
				site_display: site_html,
				actions_display: actions_html,
				raw_app: app
			};
		});

		// Detect EasyTable from frappe_toolkit / window
		const EasyTable = (window.ditech && window.ditech.ui && window.ditech.ui.EasyTable) || window.EasyTable;

		if (EasyTable) {
			const columns = [
				{
					fieldname: 'app_display',
					label: __('App Name'),
					fieldtype: 'HTML',
					width: 170,
					freeze: true,
					cell_decorator: {
						body(value, row) {
							const app_name = (row && (row.app_name || (row.raw_app && row.raw_app.app_name))) || '';
							return {
								styles: {
									fontWeight: '600',
									color: 'var(--text-color, #0f172a)'
								},
								attributes: {
									'data-value': app_name,
									'title': app_name
								}
							};
						}
					}
				},
				{
					fieldname: 'app_title',
					label: __('Title'),
					fieldtype: 'HTML',
					width: 160,
					cell_decorator: {
						body(value, row) {
							const title = (row && row.raw_app && (row.raw_app.app_title || row.raw_app.app_name)) || '';
							return {
								attributes: {
									'data-value': title,
									'title': title
								}
							};
						}
					}
				},
				{
					fieldname: 'version_display',
					label: __('Version'),
					fieldtype: 'HTML',
					width: 110,
					cell_decorator: {
						body(value, row) {
							const version = (row && row.raw_app && row.raw_app.app_version) || '';
							const display = version ? `v${version}` : '';
							return {
								attributes: {
									'data-value': display,
									'title': display
								}
							};
						}
					}
				},
				{
					fieldname: 'branch_display',
					label: __('Current Branch'),
					fieldtype: 'HTML',
					width: 150,
					cell_decorator: {
						body(value, row) {
							const branch = (row && row.raw_app && row.raw_app.branch) || '';
							return {
								attributes: {
									'data-value': branch,
									'title': branch
								}
							};
						}
					}
				},
				{
					fieldname: 'upstream_display',
					label: __('Upstream / Remote'),
					fieldtype: 'HTML',
					width: 170,
					cell_decorator: {
						body(value, row) {
							const tracking = (row && row.raw_app && row.raw_app.tracking_branch && row.raw_app.tracking_branch !== '-') ? row.raw_app.tracking_branch : '';
							const remote = (row && row.raw_app && row.raw_app.remote_name) || '';
							const val = tracking || remote || '';
							return {
								attributes: {
									'data-value': val,
									'title': val
								}
							};
						}
					}
				},
				{
					fieldname: 'init_branch_display',
					label: __('Init Branch'),
					fieldtype: 'HTML',
					width: 130,
					cell_decorator: {
						body(value, row) {
							const init_branch = (row && row.raw_app && row.raw_app.init_branch) || '';
							return {
								attributes: {
									'data-value': init_branch,
									'title': init_branch ? __('Init branch (apps.json): {0}', [init_branch]) : ''
								}
							};
						}
					}
				},
				{
					fieldname: 'remote_display',
					label: __('Git Remote Link'),
					fieldtype: 'HTML',
					width: 320,
					cell_decorator: {
						body(value, row) {
							const git_url = (row && row.raw_app && row.raw_app.remote_url) || (row && row.remote_url) || '';
							return {
								styles: {
									width: '100%'
								},
								attributes: {
									'data-value': git_url,
									'title': git_url
								}
							};
						}
					}
				},
				{
					fieldname: 'commit_display',
					label: __('Latest Commit'),
					fieldtype: 'HTML',
					width: 280,
					cell_decorator: {
						body(value, row) {
							const commit_msg = (row && row.raw_app && row.raw_app.latest_commit && row.raw_app.latest_commit.message) || '';
							return {
								attributes: {
									'data-value': commit_msg,
									'title': commit_msg
								}
							};
						}
					}
				},
				{
					fieldname: 'status_display',
					label: __('Status'),
					fieldtype: 'HTML',
					width: 130,
					align: 'center',
					cell_decorator: {
						body(value, row) {
							const status = (row && row.raw_app && (row.raw_app.is_repo ? (row.raw_app.is_clean ? 'Clean' : `${row.raw_app.uncommitted_count} Modified`) : 'Not Git')) || '';
							return {
								attributes: {
									'data-value': status,
									'title': status
								}
							};
						}
					}
				},
				{
					fieldname: 'site_display',
					label: __('Site Status'),
					fieldtype: 'HTML',
					width: 110,
					align: 'center',
					cell_decorator: {
						body(value, row) {
							const site = (row && row.raw_app && (row.raw_app.is_installed ? 'Installed' : 'Available')) || '';
							return {
								attributes: {
									'data-value': site,
									'title': site
								}
							};
						}
					}
				},
				{
					fieldname: 'actions_display',
					label: __('Actions'),
					fieldtype: 'HTML',
					width: 140,
					no_filter: true,
					align: 'center',
					cell_decorator: {
						body() {
							return {
								attributes: {
									'data-value': '',
									'title': false
								}
							};
						}
					}
				}
			];

			this.easy_table_instance = new EasyTable({
				parent: $mount[0],
				columns: columns,
				data: table_data,
				pagination: {
					enabled: true,
					pageSize: 25
				}
			});

			const self = this;
			this.sync_cell_attributes();

			if (this.easy_table_instance.bus) {
				const bus_events = ['table:render', 'sort:change', 'sort:reset', 'pagination:page-change', 'filter:change'];
				bus_events.forEach(ev => {
					this.easy_table_instance.bus.on(ev, () => {
						setTimeout(() => self.sync_cell_attributes(), 0);
					});
				});
			}
		} else {
			// Fallback standard table if EasyTable is not found
			this.render_fallback_table($mount, table_data);
		}
	},

	sync_cell_attributes: function () {
		const $mount = this.page.main.find('.git-app-table-mount');
		$mount.find('.easy-table-row, tr').each(function () {
			const $row = $(this);
			$row.find('.easy-table-cell, td').each(function () {
				const $cell = $(this);
				const fieldname = $cell.data('fieldname') || $cell.attr('data-fieldname');

				if (fieldname === 'remote_display' || $cell.find('.remote-box').length) {
					const git_url = $cell.find('.btn-copy-url').data('url') || $cell.find('.remote-box').data('value') || $cell.find('.remote-url-text').attr('title') || $cell.find('.remote-url-text').text().trim() || '';
					this.setAttribute('data-value', git_url);
					this.dataset.value = git_url;
					if (git_url) {
						this.setAttribute('title', git_url);
					} else {
						this.removeAttribute('title');
					}
				} else if (fieldname === 'actions_display' || $cell.find('.action-buttons').length) {
					this.removeAttribute('title');
					this.setAttribute('data-value', '');
					this.dataset.value = '';
				} else {
					const titleAttr = this.getAttribute('title') || '';
					const dataVal = this.getAttribute('data-value') || this.dataset.value || '';

					if (titleAttr.includes('<') && titleAttr.includes('>')) {
						const cleanText = $cell.text().replace(/\s+/g, ' ').trim();
						if (cleanText) {
							this.setAttribute('title', cleanText);
						} else {
							this.removeAttribute('title');
						}
					}

					if (dataVal.includes('<') && dataVal.includes('>')) {
						const cleanText = $cell.text().replace(/\s+/g, ' ').trim();
						this.setAttribute('data-value', cleanText);
						this.dataset.value = cleanText;
					}
				}
			});
		});
	},

	render_fallback_table: function ($mount, table_data) {
		let rows_html = '';
		table_data.forEach((row, idx) => {
			const app_name = (row.raw_app && row.raw_app.app_name) || row.app_name || '';
			const app_title = (row.raw_app && (row.raw_app.app_title || row.raw_app.app_name)) || '';
			const app_version = (row.raw_app && row.raw_app.app_version) ? `v${row.raw_app.app_version}` : '';
			const branch = (row.raw_app && row.raw_app.branch) || '';
			const tracking = (row.raw_app && row.raw_app.tracking_branch && row.raw_app.tracking_branch !== '-') ? row.raw_app.tracking_branch : ((row.raw_app && row.raw_app.remote_name) || '');
			const init_branch = (row.raw_app && row.raw_app.init_branch) || '';
			const git_url = (row.raw_app && row.raw_app.remote_url) || '';
			const commit_msg = (row.raw_app && row.raw_app.latest_commit && row.raw_app.latest_commit.message) || '';
			const status = (row.raw_app && (row.raw_app.is_repo ? (row.raw_app.is_clean ? 'Clean' : `${row.raw_app.uncommitted_count} Modified`) : 'Not Git')) || '';
			const site = (row.raw_app && (row.raw_app.is_installed ? 'Installed' : 'Available')) || '';

			rows_html += `
				<tr>
					<td style="width: 40px; text-align: center; color: var(--text-muted); font-size: 11px;">${idx + 1}</td>
					<td data-value="${frappe.utils.escape_html(app_name)}" title="${frappe.utils.escape_html(app_name)}">${row.app_display}</td>
					<td data-value="${frappe.utils.escape_html(app_title)}" title="${frappe.utils.escape_html(app_title)}">${row.app_title}</td>
					<td data-value="${frappe.utils.escape_html(app_version)}" title="${frappe.utils.escape_html(app_version)}">${row.version_display}</td>
					<td data-value="${frappe.utils.escape_html(branch)}" title="${frappe.utils.escape_html(branch)}">${row.branch_display}</td>
					<td data-value="${frappe.utils.escape_html(tracking)}" title="${frappe.utils.escape_html(tracking)}">${row.upstream_display}</td>
					<td data-value="${frappe.utils.escape_html(init_branch)}" title="${frappe.utils.escape_html(init_branch ? `Init branch (apps.json): ${init_branch}` : '')}">${row.init_branch_display}</td>
					<td data-value="${frappe.utils.escape_html(git_url)}" title="${frappe.utils.escape_html(git_url)}">${row.remote_display}</td>
					<td data-value="${frappe.utils.escape_html(commit_msg)}" title="${frappe.utils.escape_html(commit_msg)}">${row.commit_display}</td>
					<td data-value="${frappe.utils.escape_html(status)}" title="${frappe.utils.escape_html(status)}">${row.status_display}</td>
					<td data-value="${frappe.utils.escape_html(site)}" title="${frappe.utils.escape_html(site)}">${row.site_display}</td>
					<td>${row.actions_display}</td>
				</tr>
			`;
		});

		$mount.html(`
			<div class="git-table-wrapper">
				<table class="table git-table">
					<thead>
						<tr>
							<th style="width: 40px; text-align: center;">#</th>
							<th>${__('App Name')}</th>
							<th>${__('Title')}</th>
							<th>${__('Version')}</th>
							<th>${__('Current Branch')}</th>
							<th>${__('Upstream / Remote')}</th>
							<th>${__('Init Branch')}</th>
							<th>${__('Git Remote Link')}</th>
							<th>${__('Latest Commit')}</th>
							<th>${__('Status')}</th>
							<th>${__('Site')}</th>
							<th style="width: 140px;">${__('Actions')}</th>
						</tr>
					</thead>
					<tbody>
						${rows_html}
					</tbody>
				</table>
			</div>
		`);
	},

	copy_all_git_urls: function () {
		const skip_apps = new Set(['frappe', 'hrms', 'erpnext', 'payments']);
		const apps = (this.filtered_apps || []).filter(app => app && app.app_name && app.remote_url && !skip_apps.has(app.app_name));
		if (!apps.length) {
			frappe.show_alert({
				message: __('No apps to copy in the current filter.'),
				indicator: 'orange'
			}, 4);
			return;
		}

		const get_commands = apps.map(app => {
			const url = (app.remote_url || '').trim();
			const init_branch = (app.init_branch || '').trim();
			if (init_branch === 'develop') {
				return `bench get-app ${url} --branch develop`;
			}
			return `bench get-app ${url}`;
		});

		const site_name = (this.summary && (this.summary.selected_site || this.summary.current_site)) || this.current_site || 'site_name';
		const install_commands = apps.map(app => `bench --site ${site_name} install-app ${app.app_name}`);

		const blocks = [];
		if (get_commands.length) {
			blocks.push(get_commands.join('\n'));
		}
		if (install_commands.length) {
			blocks.push(install_commands.join('\n'));
		}

		frappe.utils.copy_to_clipboard(blocks.join('\n\n'));
		frappe.show_alert({
			message: __('Copied {0} get-app and {1} install-app command(s)', [get_commands.length, install_commands.length]),
			indicator: 'green'
		}, 4);
	},

	show_commit_log_modal: function (app_name) {
		const dialog = new frappe.ui.Dialog({
			title: __(`Git Commit Log — ${app_name}`),
			size: 'large',
			fields: [
				{
					fieldtype: 'HTML',
					fieldname: 'log_html'
				}
			],
			primary_action_label: __('Close'),
			primary_action: function () {
				dialog.hide();
			}
		});

		dialog.fields_dict.log_html.$wrapper.html(`
			<div class="text-center p-4">
				<i class="fa fa-spinner fa-spin fa-2x text-muted"></i>
				<div class="mt-2 text-muted">${__('Loading commits for {0}...', [app_name])}</div>
			</div>
		`);

		dialog.show();

		frappe.call({
			method: 'extended_reports.extended_reports.page.git_app_explorer.api.get_app_git_log',
			args: { app_name: app_name, limit: 30 },
			callback: function (r) {
				if (r && r.message && r.message.commits) {
					const commits = r.message.commits;
					if (commits.length === 0) {
						dialog.fields_dict.log_html.$wrapper.html(`
							<div class="text-center text-muted p-4">${__('No commits found.')}</div>
						`);
						return;
					}

					let items_html = commits.map(c => `
						<div class="commit-timeline-item">
							<div class="commit-log-header">
								<div>
									<span class="commit-log-hash">${c.short_hash}</span>
									${c.refs ? `<span class="badge badge-info" style="font-size: 10px; margin-left: 6px;">${frappe.utils.escape_html(c.refs)}</span>` : ''}
								</div>
								<div class="commit-log-author">
									<strong>${frappe.utils.escape_html(c.author)}</strong> · <span title="${c.date}">${c.relative_date}</span>
								</div>
							</div>
							<div class="commit-log-subject">${frappe.utils.escape_html(c.message)}</div>
						</div>
					`).join('');

					dialog.fields_dict.log_html.$wrapper.html(`
						<div style="max-height: 480px; overflow-y: auto;">
							${items_html}
						</div>
					`);
				}
			}
		});
	},

	show_git_diff_modal: function (app_name) {
		const dialog = new frappe.ui.Dialog({
			title: __(`Git Status & Diff — ${app_name}`),
			size: 'large',
			fields: [
				{
					fieldtype: 'HTML',
					fieldname: 'diff_html'
				}
			],
			primary_action_label: __('Close'),
			primary_action: function () {
				dialog.hide();
			}
		});

		dialog.fields_dict.diff_html.$wrapper.html(`
			<div class="text-center p-4">
				<i class="fa fa-spinner fa-spin fa-2x text-muted"></i>
				<div class="mt-2 text-muted">${__('Loading changes for {0}...', [app_name])}</div>
			</div>
		`);

		dialog.show();

		frappe.call({
			method: 'extended_reports.extended_reports.page.git_app_explorer.api.get_app_git_diff',
			args: { app_name: app_name },
			callback: function (r) {
				if (r && r.message) {
					const files = r.message.files || [];
					const diff = r.message.diff || '';

					let files_pills = files.map(f => `
						<span class="badge" style="background:#fef3c7; color:#b45309; margin: 2px 4px; font-family: monospace;">
							${f.status} ${frappe.utils.escape_html(f.file)}
						</span>
					`).join('');

					if (!files_pills) {
						files_pills = `<span class="text-success"><i class="fa fa-check"></i> ${__('Working tree is clean')}</span>`;
					}

					dialog.fields_dict.diff_html.$wrapper.html(`
						<div style="margin-bottom: 12px;">
							<div style="font-weight: 600; font-size: 12px; margin-bottom: 6px; text-transform: uppercase; color: var(--text-muted);">
								${__('Changed Files')} (${files.length})
							</div>
							<div style="margin-bottom: 14px;">${files_pills}</div>
							<div style="font-weight: 600; font-size: 12px; margin-bottom: 6px; text-transform: uppercase; color: var(--text-muted);">
								${__('Working Tree Diff')}
							</div>
							<pre class="diff-view-pre">${frappe.utils.escape_html(diff)}</pre>
						</div>
					`);
				}
			}
		});
	}
});
