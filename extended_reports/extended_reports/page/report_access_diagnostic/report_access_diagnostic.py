import frappe
from frappe import _
from frappe.utils import has_common


@frappe.whitelist()
def diagnose(report: str, user: str):
	if not (frappe.has_permission("Report", "read") and frappe.has_permission("User", "read")):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	if not report or not user:
		frappe.throw(_("Report and User are required"))

	if not frappe.db.exists("Report", report):
		return {
			"can_view": False,
			"reason": _("Report {0} does not exist.").format(frappe.bold(report)),
			"report": report,
			"user": user,
			"checks": [{"label": _("Report Exists"), "status": "Fail", "detail": _("Not found")}],
		}

	report_doc = frappe.get_doc("Report", report)
	user_doc = frappe.get_doc("User", user)

	user_roles = frappe.get_roles(user)
	report_roles = [d.role for d in frappe.get_all("Has Role", fields=["role"], filters={"parent": report, "parenttype": "Report"})]

	custom_roles = []
	try:
		from frappe.core.doctype.custom_role.custom_role import get_custom_allowed_roles

		custom_roles = get_custom_allowed_roles("report", report) or []
	except Exception:
		custom_roles = []

	effective_roles = custom_roles if custom_roles else report_roles
	matching_roles = [r for r in effective_roles if r in user_roles]
	has_role_match = has_common(user_roles, effective_roles) if effective_roles else True

	# Core Report.is_permitted() logic (v14): no allowed roles => allowed; else must match.
	core_permitted = bool(effective_roles == [] or has_role_match)
	is_admin = user == "Administrator" or "Administrator" in user_roles

	can_view = True
	reasons = []
	checks = []

	checks.append({
		"label": _("Report"),
		"status": "Pass",
		"detail": _("{0} (Type: {1}, Module: {2})").format(
			frappe.bold(report_doc.name), report_doc.report_type or "-", report_doc.module or "-"
		),
	})

	if report_doc.disabled:
		can_view = False
		reasons.append(_("Report is disabled."))
		checks.append({"label": _("Report Disabled"), "status": "Fail", "detail": _("Yes - disabled reports cannot be opened.")})
	else:
		checks.append({"label": _("Report Disabled"), "status": "Pass", "detail": _("No")})

	if not user_doc.enabled:
		can_view = False
		reasons.append(_("User is disabled."))
		checks.append({"label": _("User Enabled"), "status": "Fail", "detail": _("No")})
	else:
		checks.append({"label": _("User Enabled"), "status": "Pass", "detail": _("Yes")})

	checks.append({
		"label": _("User Roles"),
		"status": "Info",
		"detail": ", ".join(user_roles) if user_roles else _("(none)"),
	})

	checks.append({
		"label": _("Report Roles (Has Role)"),
		"status": "Info",
		"detail": ", ".join(report_roles) if report_roles else _("(none set on Report)"),
	})

	if custom_roles:
		checks.append({
			"label": _("Custom Role Override (Role Permission for Page and Report)"),
			"status": "Info",
			"detail": ", ".join(custom_roles),
		})
	else:
		checks.append({
			"label": _("Custom Role Override (Role Permission for Page and Report)"),
			"status": "Info",
			"detail": _("None (Report's own Roles are used)"),
		})

	checks.append({
		"label": _("Effective Allowed Roles"),
		"status": "Info",
		"detail": ", ".join(effective_roles) if effective_roles else _("(none) - no role restriction at report level"),
	})

	if not effective_roles:
		checks.append({
			"label": _("Role Match"),
			"status": "Pass",
			"detail": _("No role restriction on report (core allows when no roles are set)."),
		})
	elif has_role_match:
		checks.append({
			"label": _("Role Match"),
			"status": "Pass",
			"detail": _("Matching role(s): {0}").format(", ".join(matching_roles)),
		})
	else:
		can_view = False
		reasons.append(_("User does not have any of the required role(s): {0}").format(", ".join(effective_roles)))
		checks.append({
			"label": _("Role Match"),
			"status": "Fail",
			"detail": _("No matching role. User needs one of: {0}").format(", ".join(effective_roles)),
		})

	# Ref DocType permissions (this is the actual blocker in query_report.get_report_doc)
	ref_dt = report_doc.ref_doctype
	if ref_dt:
		try:
			has_ref_report = frappe.has_permission(ref_dt, "report", user=user)
		except Exception as e:
			has_ref_report = None
			checks.append({
				"label": _("Ref DocType Report Permission"),
				"status": "Warn",
				"detail": _("{0} - could not evaluate: {1}").format(ref_dt, str(e)),
			})
		else:
			if has_ref_report:
				checks.append({
					"label": _("Ref DocType Report Permission"),
					"status": "Pass",
					"detail": _("{0}: Yes (user can get reports on this doctype)").format(ref_dt),
				})
			else:
				can_view = False
				reasons.append(
					_("You don't have permission to get a report on: {0}").format(ref_dt)
				)
				checks.append({
					"label": _("Ref DocType Report Permission"),
					"status": "Fail",
					"detail": _("{0}: No - missing 'Report' permission on this DocType (this blocks opening the report).").format(ref_dt),
				})

		try:
			has_ref_read = frappe.has_permission(ref_dt, "read", user=user)
		except Exception:
			has_ref_read = None
		if has_ref_read is not None:
			checks.append({
				"label": _("Ref DocType Read Permission (context)"),
				"status": "Pass" if has_ref_read else "Warn",
				"detail": _("{0}: {1}").format(ref_dt, _("Yes") if has_ref_read else _("No")),
			})
	else:
		checks.append({
			"label": _("Ref DocType"),
			"status": "Info",
			"detail": _("(none)"),
		})

	if is_admin:
		checks.append({"label": _("Administrator"), "status": "Info", "detail": _("User is Administrator.")})

	if can_view and not core_permitted:
		# should not happen given logic above, but keep safe
		can_view = False
		reasons.append(_("Core report permission check did not pass."))

	if can_view:
		reason = _("User can view this report (based on Report access + Ref DocType report permission checks).")
	else:
		reason = " ".join(reasons) if reasons else _("User cannot view this report.")

	return {
		"can_view": can_view,
		"reason": reason,
		"report": report,
		"user": user,
		"report_disabled": bool(report_doc.disabled),
		"user_enabled": bool(user_doc.enabled),
		"report_roles": report_roles,
		"custom_roles": custom_roles,
		"effective_roles": effective_roles,
		"matching_roles": matching_roles,
		"user_roles": user_roles,
		"checks": checks,
	}
