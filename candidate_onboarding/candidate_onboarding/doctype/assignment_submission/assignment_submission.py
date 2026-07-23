import frappe
from frappe import _
from frappe.model.document import Document


class AssignmentSubmission(Document):

    def before_insert(self):
        
        

        # -------------------------
        # Assignment Token Required
        # -------------------------

        if not self.assignment_token:
            frappe.throw(_("Invalid Assignment Link."))

        # -------------------------
        # Find Candidate Application
        # -------------------------

        candidate = frappe.db.get_value(
            "Candidate Application",
            {
                "assignment_token": self.assignment_token
            },
            [
                "name",
                "submitted_assignment"
            ],
            as_dict=True
        )

        if not candidate:
            frappe.throw(_("Invalid Assignment Link."))

        # -------------------------
        # Already Submitted?
        # -------------------------

        if candidate.submitted_assignment:
            frappe.throw(_("CHECK-1."))

        # -------------------------
        # Set Candidate Application
        # -------------------------

        self.candidate_application = candidate.name

        # -------------------------
        # Duplicate Assignment Submission
        # -------------------------

        if frappe.db.exists(
            "Assignment Submission",
            {
                "assignment_token": self.assignment_token
            }
        ):
            frappe.throw(_("CHECK-2."))

    def after_insert(self):

        candidate = frappe.get_doc(
            "Candidate Application",
            self.candidate_application
        )

        # Candidate Application me submitted assignment update karo
        candidate.db_set(
            "submitted_assignment",
            self.assignment_file,
            update_modified=False
        )

        candidate.db_set(
            "assignment_status",
            "Completed",
            update_modified=False
        )

        candidate.db_set(
            "current_stage",
            "Assignment Submitted",
            update_modified=False
        )