// Support multi-level breadcrumbs for Custom pages in Frappe
if (!frappe.breadcrumbs._supports_multi_crumbs) {
  frappe.breadcrumbs._supports_multi_crumbs = true;
  const original_set_custom_breadcrumbs = frappe.breadcrumbs.set_custom_breadcrumbs.bind(frappe.breadcrumbs);

  frappe.breadcrumbs.set_custom_breadcrumbs = function(breadcrumbs) {
    if (breadcrumbs.items && Array.isArray(breadcrumbs.items)) {
      breadcrumbs.items.forEach((item, index) => {
        this.append_breadcrumb_element(item.route, item.label);
        if (index === breadcrumbs.items.length - 1) {
          this.$breadcrumbs.find('li').last().addClass('disabled');
        }
      });
    } else {
      original_set_custom_breadcrumbs(breadcrumbs);
    }
  };
}

frappe.pages['list-data'].on_page_load = function(wrapper) {
  var page = frappe.ui.make_app_page({
    parent: wrapper,
    title: 'User List',
    single_column: true
  });

  wrapper.page = page;

  // static container
  $(page.body).html(`
    <div class="container mt-3">
      <div id="table-area"></div>
    </div>
  `);
};


frappe.pages['list-data'].on_page_show = function(wrapper) {
  // Setup multi-level breadcrumbs
  frappe.breadcrumbs.add({
    type: 'Custom',
    items: [
      { label: __('Frappe Toolkit'), route: '/app' },
      { label: __('User List'), route: '#' }
    ]
  });

  const page = wrapper.page;

  // sample data
  const data = [
    { id: 'EMP-001', name: 'John Doe' },
    { id: 'EMP-002', name: 'Jane Smith' },
    { id: 'EMP-003', name: 'Mike Johnson' }
  ];

  let html = `
    <table class="table table-bordered">
      <thead>
        <tr>
          <th>ID</th>
          <th>Name</th>
          <th>Action</th>
        </tr>
      </thead>
      <tbody>
  `;

  data.forEach(row => {
    html += `
      <tr>
        <td>${row.id}</td>
        <td>${row.name}</td>
        <td>
          <button class="btn btn-sm btn-primary view-btn"
            data-id="${row.id}"
            data-name="${row.name}">
            View
          </button>
        </td>
      </tr>
    `;
  });

  html += `</tbody></table>`;

  // render
  $('#table-area').html(html);

  // prevent duplicate binding
  $('#table-area .view-btn').off('click').on('click', function() {
    const row = {
      id: $(this).data('id'),
      name: $(this).data('name')
    };

    // optional: pass full object
    frappe.route_options = row;

    // go detail page
    frappe.set_route('data-detail', row.id);
  });
};
