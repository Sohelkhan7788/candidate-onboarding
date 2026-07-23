import frappe
from frappe.utils import pretty_date

def get_context(context):

    job_name = frappe.form_dict.get("name")

    context.job_name = job_name

    if job_name:
        context.job = frappe.get_doc("Job Open", job_name)

        # Company Settings
        context.settings = frappe.get_single("Career Page Settings")

        # Time since job was posted
        context.posted_time = pretty_date(context.job.creation)