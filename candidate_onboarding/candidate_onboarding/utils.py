import json
import secrets
import frappe
from frappe import _

def get_email_template(template, context):
    frappe.log_error(
        title="Email Template Debug",
        message=f"""
Template: {repr(template)}

Context Keys: {list(context.keys()) if isinstance(context, dict) else type(context)}
"""
    )

    email_template = frappe.get_doc("Email Template", template)

    return frappe.render_template(
        email_template.response_html,
        context,
    )

def get_or_create_token(doc, fieldname):
    """Return existing token or generate a new one."""

    token = doc.get(fieldname)

    if token:
        return token

    token = secrets.token_urlsafe(32)

    doc.db_set(
        fieldname,
        token,
        # update_modified=False
    )

    # doc.reload()

    token = doc.get(fieldname)

    if not token:
        frappe.throw(_("Unable to generate secure token."))

    return token


def render_email(template_name, context, email_source=None):
    """
    Returns:
        subject, message
    """

    template = frappe.get_doc(
        "Email Template",
        template_name
    )

    subject = frappe.render_template(
        template.subject,
        context
    )

    body = email_source or template.response_html

    message = frappe.render_template(
        body,
        context
    )

    return subject, message


def send_email(email, subject, message, now=False):

    frappe.sendmail(
        recipients=[email],
        subject=subject,
        message=message,
        now=now
    )
def delete_file_by_url(file_url):
    """Delete File document and physical file by file URL."""

    if not file_url:
        return

    file_name = frappe.db.get_value("File", {"file_url": file_url}, "name")

    if not file_name:
        return

    try:
        frappe.delete_doc("File", file_name, force=True)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Delete File Error")