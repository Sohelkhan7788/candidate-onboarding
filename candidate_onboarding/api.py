import frappe

from frappe.utils import today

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

