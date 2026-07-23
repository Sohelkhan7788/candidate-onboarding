import frappe
import json
from frappe.model.document import Document


class DocumentSubmission(Document):

    def validate(self):

        # Upload API se save hone par mandatory validation skip hogi
        if self.flags.ignore_mandatory_document_validation:
            return

        documents = json.loads(self.document_json or "[]")

        # Mandatory Document Validation
        for doc in documents:
            if doc.get("mandatory") and not doc.get("file_url"):
                frappe.throw(f"{doc['document']} is mandatory.")