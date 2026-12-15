import frappe
from frappe import _
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from ditech_core import constants as CONST
from erpnext import get_default_company
from frappe.custom.doctype.property_setter.property_setter import make_property_setter

doctype_report = 'Report'

def after_migration():
    make_custom_field_for_report()

def make_custom_field_for_report():
    custom_fields = {
        doctype_report: [
            {
                "label": _("Description"),
                "fieldname": "custom_desc_section",
                "fieldtype": "Section Break",
                "insert_after": "timeout",
                "module": "Extended Reports",
                "collapsible": 1,
            },
            {
                "fieldname": "custom_description",
                "fieldtype": "Text Editor",
                "insert_after": "custom_desc_section",
                "module": "Extended Reports",
            },
    
        ]
    }

    create_custom_fields(custom_fields)