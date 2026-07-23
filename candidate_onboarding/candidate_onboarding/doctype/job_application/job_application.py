import frappe
from frappe import _
import re
from frappe.model.document import Document
from frappe.utils import getdate, today


class JobApplication(Document):

    def validate(self):
        self.validate_duplicate_application()
        self.validate_email()
        self.validate_resume()
        self.validate_internship_dates()
        

    def validate_duplicate_application(self):
        existing = frappe.db.exists(
            "Job Application",
            {
                "email": self.email,
                "job_id": self.job_id,   
                "name": ["!=", self.name]
            }
        )

        if existing:
            frappe.throw(_("You have already applied for this job."))

    def after_insert(self):

# Jeise hi job application save hoti hai Candidate application Document bnata hai
        self.create_candidate_application() 

    def create_candidate_application(self):
        candidate = frappe.new_doc("Candidate Application")


# Candidate Application ke sare field name collect karta hai
        candidate_fields = {
            df.fieldname for df in candidate.meta.fields
        }

        for df in self.meta.fields:
            if df.fieldname in candidate_fields:
                candidate.set(df.fieldname, self.get(df.fieldname))

        candidate.insert(ignore_permissions=True)

        if "candidate_id" in candidate_fields and not candidate.candidate_id:
            candidate.db_set("candidate_id", candidate.name)

    def validate_email(self):
        if self.email:
            pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

            if not re.match(pattern, self.email):
                frappe.throw(_("Invalid email address."))

    def validate_resume(self):
        if self.resume:
            file_doc = frappe.get_doc("File", {"file_url": self.resume})

            max_size = 5*1024*1024 # 5 MB in bytes

            if file_doc.file_size > max_size:
                frappe.throw("Resume file size must not exceed 5 MB.")

    def validate_internship_dates(self):

        if self.intership_from_date and self.internship_to_date:

            # From Date > To Date
            if getdate(self.intership_from_date) > getdate(self.internship_to_date):
                frappe.throw("Internship From Date cannot be greater than Internship To Date.")

            # From Date past me nahi honi chahiye
            if getdate(self.intership_from_date) < getdate(today()):
                frappe.throw("Internship From Date cannot be in the past.")

            # To Date past me nahi honi chahiye
            if getdate(self.internship_to_date) < getdate(today()):
                frappe.throw("Internship To Date cannot be in the past.")
            # From Date == To Date
            if getdate(self.intership_from_date) == getdate(self.internship_to_date):
                frappe.throw("Internship From Date and Internship To Date cannote be the same.")    


        