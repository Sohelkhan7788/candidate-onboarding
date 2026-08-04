import frappe
from frappe import _
from frappe.utils.file_manager import save_file

from candidate_onboarding.candidate_onboarding.utils import delete_file_by_url

ALLOWED_UPLOAD_FIELDS = {
    "resume",
    "assignment_attachment",
    "upload_agreement",
}

@frappe.whitelist(allow_guest=True)
def get_career_page_settings():

    settings = frappe.get_single("Career Page Settings")

    return {
        "company_logo": settings.company_logo,
        "company_name": settings.company_name,
        "header_title": settings.header_title,
        "header_subtitle": settings.header_subtitle,
        "background_color": settings.background_color,
        "text_color": settings.text_color
    }

@frappe.whitelist(allow_guest=True)
def get_job_details(job):

    doc = frappe.get_doc("Job Open", job)

    return {
        "job_id": doc.job_id,
        "designation": doc.designation,
        "function": doc.function,
        "location": doc.location,
        "education": doc.education,
        "experience_level": doc.experience_level,
        "member_type": doc.member_type
    }




@frappe.whitelist()
def upload_candidate_file(docname, fieldname):

    if fieldname not in ALLOWED_UPLOAD_FIELDS:
        frappe.throw(_("Invalid upload field."))

    file = frappe.request.files.get("file")

    if not file:
        frappe.throw(_("No file selected."))

    doc = frappe.get_doc("Candidate Application", docname)

    extension = file.filename.rsplit(".", 1)[-1].lower()

    if extension not in {"pdf", "doc", "docx"}:
        frappe.throw(_("Only PDF, DOC and DOCX files are allowed."))

    content = file.stream.read()

    if len(content) > 10 * 1024 * 1024:
        frappe.throw(_("Maximum file size is 10 MB."))

    old_file = doc.get(fieldname)

    if old_file:
        delete_file_by_url(old_file)

    uploaded = save_file(
        fname=file.filename,
        content=content,
        dt=doc.doctype,
        dn=doc.name,
        is_private=1,
    )

    doc.db_set(fieldname, uploaded.file_url)

    return {
        "success": True,
        "file_url": uploaded.file_url,
        "file_name": uploaded.file_name,
    }

@frappe.whitelist()
def remove_candidate_file(docname, fieldname):

    if fieldname not in ALLOWED_UPLOAD_FIELDS:
        frappe.throw(_("Invalid upload field."))

    doc = frappe.get_doc("Candidate Application", docname)

    old_file = doc.get(fieldname)

    if old_file:
        delete_file_by_url(old_file)

    doc.db_set(fieldname, "")

    return {
        "success": True
    }