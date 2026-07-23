import json
import frappe
from frappe import _
from frappe.utils import getdate, today
from frappe.model.document import Document


class InterviewPanel(Document):
    
    def validate(self):

        if self.date and getdate(self.date) < getdate(today()):
            frappe.throw(_("Interview Date cannot be in the past."))

    def after_insert(self):
        self.send_technical_round_mail()

    def on_update(self):
        update_candidate_status(self)

    def send_technical_round_mail(self):

        # Candidate Application
        candidate = frappe.get_doc(
            "Candidate Application",
            self.candidate
        )

        # Email Template
        template = frappe.get_doc(
            "Email Template",
            "Technical Round Mail"
        )

        # Render Mail Body
        message = frappe.render_template(
            template.response_html,
            {"doc": self}
        )

        # Send Mail
        frappe.sendmail(
            recipients=[candidate.email],
            subject=frappe.render_template(
                template.subject,
                {"doc": self}
            ),
            message=message
        )

        # Update Journey Stage
        candidate.current_stage = "Interview Scheduled"
        candidate.save(ignore_permissions=True)


@frappe.whitelist()
def get_email_template(template, doc):

    if isinstance(doc, str):
        doc = frappe._dict(json.loads(doc))

    template_doc = frappe.get_doc("Email Template", template)

    body = frappe.render_template(
        template_doc.response_html,
        {
            "doc": doc
        }
    )

    return body


def update_candidate_status(doc):

    if isinstance(doc, str):
        doc = frappe.get_doc("Interview Panel", doc)

    values = {
        "status": doc.status
    }

    if doc.status in ["Pending", "In Progress"]:
        values["current_stage"] = "Interview Scheduled"

    elif doc.status in ["Selected", "Rejected"]:
        values["current_stage"] = "Interview Completed"

    frappe.db.set_value(
        "Candidate Application",
        doc.candidate,
        values
    )

