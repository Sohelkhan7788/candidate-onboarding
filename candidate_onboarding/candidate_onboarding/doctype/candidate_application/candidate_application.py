import frappe
import json
import secrets
from frappe import _
from frappe.utils import now_datetime
from frappe.model.document import Document
from candidate_onboarding.candidate_onboarding.utils import (
    get_or_create_token,
    render_email,
    get_email_template as render_template_body,
)


class CandidateApplication(Document):


        

    def before_insert(self):

        if not self.status:
            self.status = "Pending"

        if not self.current_stage:
            self.current_stage = "Application Received"

        if not self.applied_date:
            self.applied_date = frappe.utils.today()

    def after_insert(self):
        self.db_set("candidate_id", self.name)
        

@frappe.whitelist()
def get_email_template(template,
                        doc,
                        assignment_link=None,
                        assignment_attachment=None,
                        assignment_submit_url=None
                            ):

    

    if isinstance(doc, str):
        doc = json.loads(doc) # js se doc JSON string me aata hai python object bnane ke liye json.loads

    template = frappe.get_doc("Email Template", template)

    # Assignment View URL
    assignment_view_url = ""

    if assignment_link:
        assignment_view_url = assignment_link

    elif assignment_attachment:
        assignment_view_url = frappe.utils.get_url(assignment_attachment)

    frappe.errprint(f"assignment_view_url = {assignment_view_url}")


    body = frappe.render_template(
        template.response_html,
        {
            "doc": doc,
            "assignment_view_url": assignment_view_url,
            "assignment_submit_url": assignment_submit_url,
        }
    )

    return body


@frappe.whitelist()
def send_assignment(
    docname,
    assignment_link=None,
    assignment_attachment=None,
    email_template=None,
    assignment_mail=None,
    email_manually_edited=0,
):
    # -------------------------
    # Fetch Candidate
    # -------------------------

    doc = frappe.get_doc(
        "Candidate Application",
        docname
    )

    # -------------------------
    # Latest Values From Form
    # -------------------------

    email_manually_edited = frappe.utils.cint(
        email_manually_edited
    )

    doc.assignment_link = assignment_link or ""
    doc.assignment_attachment = assignment_attachment or ""
    doc.email_template = email_template or ""
    doc.assignment_mail = assignment_mail or ""
    doc.email_manually_edited = email_manually_edited

    # -------------------------
    # Resend Assignment
    # -------------------------

    if doc.submitted_assignment:

        old_submission = frappe.db.get_value(
            "Assignment Submission",
            {
                "candidate_application": doc.name
            },
            "name"
        )

        if old_submission:
            frappe.delete_doc(
                "Assignment Submission",
                old_submission,
                ignore_permissions=True
            )

        # Candidate can submit new assignment again
        doc.submitted_assignment = ""

    # -------------------------
    # Validation
    # -------------------------

    if not doc.assignment_link and not doc.assignment_attachment:
        frappe.throw(
            _(
                "Please provide either Assignment Link "
                "or Assignment Attachment."
            )
        )

    if doc.assignment_link and doc.assignment_attachment:
        frappe.throw(
            _(
                "Please provide only one assignment method "
                "(Link OR Attachment)."
            )
        )

    if not doc.email:
        frappe.throw(
            _("Candidate Email is required.")
        )

    if not doc.email_template:
        frappe.throw(
            _("Please select an Email Template.")
        )

    # -------------------------
    # Assignment View URL
    # -------------------------

    assignment_url = ""

    if doc.assignment_link:
        assignment_url = doc.assignment_link

    elif doc.assignment_attachment:
        assignment_url = frappe.utils.get_url(
            doc.assignment_attachment
        )

    # -------------------------
    # Token
    # -------------------------
    
    assignment_token = get_or_create_token(
        doc,
        "assignment_token"
    )

    # -------------------------
    # Assignment Submit URL
    # -------------------------

    assignment_submit_url = (
        f"{frappe.utils.get_url()}/submit-assignment/new"
        f"?token={assignment_token}"
    )

    # -------------------------
    # Email Source
    # -------------------------

    email_source = (
        doc.assignment_mail
        if doc.email_manually_edited
        else None
    )

    # -------------------------
    # Render Email
    # -------------------------

    subject, message = render_email(
        doc.email_template,
        {
            "doc": doc,
            "assignment_view_url": assignment_url,
            "assignment_submit_url": assignment_submit_url,
        },
        email_source,
    )

    # -------------------------
    # Send Email
    # -------------------------
    # doc.assignment_mail = message
    frappe.sendmail(
        recipients=[doc.email],
        subject=subject,
        message=message
    )

    # -------------------------
    # Update Candidate
    # -------------------------

    doc.assignment_mail = message
    doc.assignment_status = "Sent"
    doc.current_stage = "Assignment Sent"

    doc.save(
        ignore_permissions=True
    )

    return "Assignment Email Sent Successfully"
@frappe.whitelist()
def get_interviews(candidate):

    return frappe.get_all(
        "Interview Panel",
        filters={
            "candidate": candidate
        },
        fields=[
            "name",
            "designation",
            "function",
            "date",
            "from_time",
            "from_min",
            "to_time",
            "to_min",
            "mode",
            "interview_type",
            "interviewer",
            "status"
        ],
        order_by="creation desc"
    )



@frappe.whitelist(allow_guest=True)
def check_assignment_status(token):

    candidate = frappe.db.get_value(
        "Candidate Application",
        {"assignment_token": token},
        [
            "submitted_assignment",
            "assignment_attachment",
            "assignment_link"
            ],
        as_dict=True
    )
    if not candidate:
        return {"valid": False}

    return {
        "valid": True,
        "submitted": bool(candidate.submitted_assignment),
        "assignment_attachment": candidate.assignment_attachment,
        "assignment_link": candidate.assignment_link
    }

@frappe.whitelist()
def get_assignment_button(assignment_submit_url=None, 
                          ):

    return frappe.render_template("""

<!-- ASSIGNMENT_BUTTON_START -->

{% if assignment_submit_url and assignment_submit_url != "#" %}

<table cellpadding="0" cellspacing="0" border="0">
<tr>
<td bgcolor="#0d6efd" style="border-radius:6px;">
<a href="{{ assignment_submit_url }}"
target="_blank"
style="
display:inline-block;
padding:14px 28px;
font-family:Arial, Helvetica, sans-serif;
font-size:15px;
font-weight:bold;
color:#ffffff;
text-decoration:none;
border-radius:6px;
">
Open Assignment
</a>
</td>
</tr>
</table>

{% else %}

<table cellpadding="0" cellspacing="0" border="0">
<tr>
<td bgcolor="#6c757d" style="border-radius:6px;">
<span
style="
display:inline-block;
padding:14px 28px;
font-family:Arial, Helvetica, sans-serif;
font-size:15px;
font-weight:bold;
color:#ffffff;
">
Assignment Not Available
</span>
</td>
</tr>
</table>

{% endif %}

<!-- ASSIGNMENT_BUTTON_END -->

""", {
        "assignment_submit_url": assignment_submit_url
    })


# ---------------------------- Collect Document V1 ------------------------ #

def merge_document_json(old_json, new_json):

    old_documents = json.loads(old_json or "[]")
    new_documents = json.loads(new_json or "[]")

    old_map = {
        doc["document"].strip().lower(): doc
        for doc in old_documents
    }

    merged_documents = []

    for new_doc in new_documents:

        key = new_doc["document"].strip().lower()

        new_doc.setdefault("mandatory", 0)
        new_doc.setdefault("file_url", "")
        new_doc.setdefault("submitted", 0)

        if key in old_map:

            old_doc = old_map[key]

            # Preserve uploaded file
            new_doc["file_url"] = old_doc.get("file_url", "")

            # Preserve submitted status
            new_doc["submitted"] = old_doc.get("submitted", 0)

        merged_documents.append(new_doc)

    return merged_documents
@frappe.whitelist()
def send_required_documents(docname):
    doc = frappe.get_doc("Candidate Application", docname)

    # ---------------- Validation ----------------
    if not doc.selected_documents:
        frappe.throw(_("Please select required documents."))
    selected_documents = json.loads(doc.selected_documents or "[]")
    if not selected_documents:
        frappe.throw(_("Please select at least one required document."))

    if not doc.document_email_template:
        frappe.throw(_("Please Select a Document Email Template"))

    # ---------------- Generate Document Token ----------------

    if not doc.document_token:
        doc.db_set(
            "document_token",
            secrets.token_urlsafe(32),
            update_modified=False
        )
        doc.reload()

    if not doc.document_token:
        frappe.throw("Unable to generate Document Token")

    # ---------------- Create / Update Document Submission ----------------

    existing_submission = frappe.db.exists(
        "Document Submission",
        {
            "candidate_application": doc.name
        }
    )

    # ---------------- First Time Send ----------------

    if not existing_submission:

        selected_documents = json.loads(doc.selected_documents or "[]")

        # Default keys add karo
        for d in selected_documents:
            d.setdefault("file_url", "")
            d.setdefault("submitted", 0)

        submission = frappe.new_doc("Document Submission")
        submission.candidate_application = doc.name
        submission.document_token = doc.document_token
        submission.status = "Sent"
        submission.document_json = json.dumps(selected_documents)

        # Skip mandatory validation while HR is sending documents
        submission.flags.ignore_mandatory_document_validation = True

        submission.insert(ignore_permissions=True)

    # ---------------- Resend Documents ----------------

    else:

        submission = frappe.get_doc(
            "Document Submission",
            existing_submission
        )

        # Merge old uploaded documents + newly selected documents
        merged_documents = merge_document_json(
            submission.document_json,
            doc.selected_documents
        )
        submission.document_json = json.dumps(merged_documents)

        # Resend ke time documents dobara editable ho jayenge
        # for d in merged_documents:
        #     d["submitted"] = 0

        submission.document_json = json.dumps(merged_documents)

        submission.status = "Sent"

        submission.flags.ignore_mandatory_document_validation = True

        submission.save(ignore_permissions=True)

    # ---------------- Generate Submit URL ----------------

    document_submit_url = (
        f"{frappe.utils.get_url()}/submit-documents/new"
        f"?token={doc.document_token}"
    )

    # ---------------- Email Template ----------------

    email_source = doc.document_mail or None

    subject, message = render_email(
        doc.document_email_template,
        {
            "doc": doc,
            "document_submit_url": document_submit_url,
        },
        email_source,
    )

    # ---------------- Send Email ----------------

    frappe.sendmail(
        recipients=[doc.email],
        subject=subject,
        message=message
    )

    # ---------------- Update Candidate Application ----------------

    doc.db_set(
        "document_mail",
        message
    )

    doc.db_set(
        "document_status",
        "Sent"
    )

    doc.db_set("current_stage", "Documents Requested")

    return "Required Documents Email Sent Successfully"

@frappe.whitelist(allow_guest=True)
def get_required_documents(token=None, candidate_id=None):

    # ---------------- Token Flow (Existing - Unchanged) ----------------

    if token:

        submission = frappe.db.get_value(
            "Document Submission",
            {
                "document_token": token
            },
            [
                "candidate_application",
                "document_json",
                "status"
            ],
            as_dict=True
        )

        if not submission:
            return {
                "valid": False
            }

        candidate = frappe.get_doc(
            "Candidate Application",
            submission.candidate_application
        )

        return {
            "valid": True,
            "already_submitted": submission.status == "Completed",

            "candidate_application": submission.candidate_application,
            "document_json": submission.document_json,
            "status": submission.status,

            "candidate_id": candidate.candidate_id,
            "candidate_name": " ".join(filter(None, [
                candidate.first_name_as_per_aadhar,
                candidate.middle_name_as_per_aadhar,
                candidate.last_name_as_per_aadhar
            ])),
            "designation": candidate.designation,
            "function": candidate.function,
            "location": candidate.location,
            "education": candidate.education
        }

    # ---------------- Candidate Flow (New) ----------------

    if candidate_id:

        candidate_name = frappe.db.get_value(
            "Candidate Application",
            {"candidate_id": candidate_id},
            "name"
        )

        if not candidate_name:
            return {"valid": False}

        candidate = frappe.get_doc(
            "Candidate Application",
            candidate_name
        )

        return {
            "valid": True,
            "candidate_id": candidate.candidate_id,
            "candidate_name": " ".join(filter(None, [
                candidate.first_name_as_per_aadhar,
                candidate.middle_name_as_per_aadhar,
                candidate.last_name_as_per_aadhar
            ])),
            "designation": candidate.designation
        }

    # ---------------- Invalid ----------------

    return {
        "valid": False
    }
@frappe.whitelist(allow_guest=True)
def save_uploaded_document(token, document_name, file_url):
    # frappe.throw("save_uploaded_document called")

    # ---------------- Find Document Submission ----------------

    submission_name = frappe.db.get_value(
        "Document Submission",
        {"document_token": token},
        "name"
    )

    if not submission_name:
        frappe.throw("Invalid Document Token")

    submission = frappe.get_doc(
        "Document Submission",
        submission_name
    )

    # ---------------- Read JSON ----------------

    documents = json.loads(submission.document_json or "[]")

    # ---------------- Update Matching Document ----------------

    document_found = False

    for doc in documents:

        if doc.get("document", "").strip().lower() == document_name.strip().lower():

            # Old uploaded file remove
            old_file = doc.get("file_url")

            if old_file and old_file != file_url:

                file_name = frappe.db.get_value(
                    "File",
                    {
                        "file_url": old_file
                    },
                    "name"
                )

                if file_name:
                    frappe.delete_doc(
                        "File",
                        file_name,
                        ignore_permissions=True
                    )

            # Save latest uploaded file
            doc["file_url"] = file_url

            # Final submit abhi nahi hua
            doc["submitted"] = 0

            document_found = True
            break

    if not document_found:
        frappe.throw(f"Document '{document_name}' not found.")

    # ---------------- Save Updated JSON ----------------

    submission.document_json = json.dumps(documents)

    submission.flags.ignore_mandatory_document_validation = True

    submission.save(ignore_permissions=True)

    # ---------------- Sync Candidate Application ----------------

    frappe.db.set_value(
        "Candidate Application",
        submission.candidate_application,
        "submitted_documents",
        submission.document_json,
        update_modified=False
    )

    # ---------------- Update Status ----------------

    uploaded_count = sum(
        1 for d in documents if d.get("file_url")
    )

    if uploaded_count > 0:
        submission.status = "Partially Submitted"

        submission.flags.ignore_mandatory_document_validation = True
        submission.save(ignore_permissions=True)

        frappe.db.set_value(
            "Candidate Application",
            submission.candidate_application,
            "document_status",
            "Partially Submitted",
            update_modified=False
        )

    # NOTE:
    # Yaha sirf "Partially Submitted" update hoga.
    # "Completed" Final Submit API me hi hoga.

    return {
        "success": True,
        "document_json": submission.document_json,
        "status": submission.status
    }
@frappe.whitelist()
def get_document_email_template(template, doc, document_submit_url=""):

    if isinstance(doc, str):
        doc = frappe.parse_json(doc)

    template_doc = frappe.get_doc(
        "Email Template",
        template
    )

    message = frappe.render_template(
        template_doc.response_html,
        {
            "doc": doc,
            "document_submit_url": document_submit_url
        }
    )

    return message
@frappe.whitelist(allow_guest=True)
def remove_uploaded_document(token, document_name):

    submission_name = frappe.db.get_value(
        "Document Submission",
        {"document_token": token},
        "name"
    )

    if not submission_name:
        frappe.throw("Invalid Token")

    submission = frappe.get_doc(
        "Document Submission",
        submission_name
    )

    documents = json.loads(
        submission.document_json or "[]"
    )

    for doc in documents:
        if doc["document"].strip().lower() == document_name.strip().lower():
            doc["file_url"] = ""
            break

    submission.document_json = json.dumps(documents)

    submission.flags.ignore_mandatory_document_validation = True
    submission.save(ignore_permissions=True)

    # Update Candidate Application
    frappe.db.set_value(
        "Candidate Application",
        submission.candidate_application,
        "submitted_documents",
        submission.document_json,
        update_modified=False
    )

    return {
        "success": True,
        "document_json": submission.document_json,
        "status": submission.status
    }
@frappe.whitelist(allow_guest=True)
def submit_uploaded_documents(token):

    # ---------------- Find Submission ----------------

    submission_name = frappe.db.get_value(
        "Document Submission",
        {"document_token": token},
        "name"
    )

    if not submission_name:
        frappe.throw("Invalid Document Token")

    submission = frappe.get_doc(
        "Document Submission",
        submission_name
    )

    # ---------------- One Time Submit ----------------

    if submission.status == "Completed":
        frappe.throw(
            "You have already submitted your documents. Please contact HR if you need to resubmit."
        )

    documents = json.loads(submission.document_json or "[]")

    # ---------------- Mandatory Validation ----------------

    missing_documents = []

    for doc in documents:
        if doc.get("mandatory") and not doc.get("file_url"):
            missing_documents.append(doc["document"])

    if missing_documents:
        frappe.throw(
            "Please upload mandatory documents:<br><br>"
            + "<br>".join(missing_documents)
        )

    # ---------------- Final Submit ----------------

    for doc in documents:
        if doc.get("file_url"):
            doc["submitted"] = 1

    submission.document_json = json.dumps(documents)
    submission.status = "Completed"
    submission.flags.ignore_mandatory_document_validation = True
    submission.save(ignore_permissions=True)

    submission.reload()

    # ---------------- Candidate Application ----------------

    frappe.db.set_value(
        "Candidate Application",
        submission.candidate_application,
        {
            "document_status": "Completed",
            "submitted_documents": submission.document_json,
            "current_stage": "Documents Submitted"
        },
        update_modified=False
    )

    return {
        "success": True,
        "status": submission.status,
        "document_json": submission.document_json
    }
@frappe.whitelist()
def remove_submitted_document(candidate, document_name):

    doc=frappe.get_doc(
        "Candidate Application",
        candidate
    )

    documents=json.loads(
        doc.submitted_documents or "[]"
    )

    for d in documents:

        if d["document"]==document_name:

            if d.get("file_url"):

                file=frappe.db.get_value(
                    "File",
                    {
                        "file_url":d["file_url"]
                    },
                    "name"
                )

                if file:

                    frappe.delete_doc(
                        "File",
                        file,
                        ignore_permissions=True
                    )

            d["file_url"]=""

            d["submitted"]=0
            selected_documents = json.loads(doc.selected_documents or "[]")

            selected_documents = [
                d for d in selected_documents
                if d["document"].strip().lower() != document_name.strip().lower()
            ]

            doc.db_set(
                "selected_documents",
                json.dumps(selected_documents),
                update_modified=False
            )

            break

    updated=json.dumps(documents)

    doc.db_set(
        "submitted_documents",
        updated,
        update_modified=False
    )

    submission=frappe.get_doc(
        "Document Submission",
        {
            "candidate_application":candidate
        }
    )

    submission.document_json=updated

    submission.flags.ignore_mandatory_document_validation=True

    submission.save(ignore_permissions=True)

    return True

@frappe.whitelist()
def get_document_button(document_submit_url=None):

    return frappe.render_template("""
<!-- DOCUMENT_BUTTON_START -->

{% if document_submit_url and document_submit_url != "#" %}

<table cellpadding="0" cellspacing="0" border="0">
<tr>
<td bgcolor="#0d6efd" style="border-radius:6px;">
<a href="{{ document_submit_url }}"
target="_blank"
style="
display:inline-block;
padding:14px 28px;
font-family:Arial;
font-size:15px;
font-weight:bold;
color:#ffffff;
text-decoration:none;
border-radius:6px;
">
Open Required Documents
</a>
</td>
</tr>
</table>

{% else %}

<table cellpadding="0" cellspacing="0" border="0">
<tr>
<td bgcolor="#6c757d" style="border-radius:6px;">
<span
style="
display:inline-block;
padding:14px 28px;
font-family:Arial;
font-size:15px;
font-weight:bold;
color:#ffffff;
">
Required Documents Not Available
</span>
</td>
</tr>
</table>

{% endif %}

<!-- DOCUMENT_BUTTON_END -->
""", {
    "document_submit_url": document_submit_url
})



# ----------------------- Offer Mail --------------------------- #
@frappe.whitelist()
def get_offer_letter_email_template(template, data):

    if isinstance(data, str):
        data = frappe.parse_json(data)

    if not data.get("name"):
        frappe.throw("Candidate Application not found.")

    # Database document (token, office lookup, etc.)
    candidate = frappe.get_doc(
        "Candidate Application",
        data.get("name")
    )

    settings = frappe.get_single(
        "Career Page Settings"
    )

    offer = frappe.db.get_value(
        "Offer Response",
        {
            "candidate_application":candidate.name
        },
        ["offer_token"],
        as_dict=True
    )
    offer_response_url = get_offer_response_url(
        offer.offer_token if offer else None
    )

    # Use latest form values instead of DB values
    preview_doc = frappe._dict(candidate.as_dict())
    preview_doc.update(data)

    # Ensure Latest Office Address is available in preview

    if preview_doc.get("office_location"):
        preview_doc.office_address = frappe.db.get_value(
            "Location",
            preview_doc.office_location,
            "address"
        )

    
    context = {
        "doc": preview_doc,
        "settings": settings,
        "offer_response_url": offer_response_url,
    }

    subject, message = render_email(
    template,
    context
)

    return {
    "success": True,
    "subject": subject,
    "message": message,
}

def generate_offer_token():
    return secrets.token_urlsafe(32)

@frappe.whitelist(allow_guest=True)
def validate_offer_token(token):

    if not token:
        return {
            "valid": False,
            "message": "Offer token is required."
        }

    offer_response = frappe.db.get_value(
        "Offer Response",
        {
            "offer_token": token
        },
        [
            "name",
            "candidate_application",
            "offer_status",
            "response_datetime"
        ],
        as_dict=True
    )

    if not offer_response:
        return {
            "valid": False,
            "message": "Invalid Offer Link."
        }

    candidate = frappe.get_doc(
        "Candidate Application",
        offer_response.candidate_application
    )

    return {
        "valid": True,
        "offer_response": offer_response.name,
        "candidate_application": candidate.name,
        "candidate_id": candidate.candidate_id,
        "candidate_name": f"{candidate.first_name_as_per_aadhar} {candidate.last_name_as_per_aadhar or ''}".strip(),
        "designation": candidate.designation,
        "function": candidate.function,
        "education": candidate.education,
        "location": candidate.location,


        # New Fields
        "joining_date": candidate.joining_date,
        "annual_salary": candidate.annual_salary,
        "probation_period": candidate.probation_period,

        # Offer Response
        "offer_status": offer_response.offer_status,
        "response_datetime": offer_response.response_datetime,
    }
def get_or_create_offer_response(candidate):

    offer_name = frappe.db.get_value(
        "Offer Response",
        {
            "candidate_application": candidate.name
        }
    )

    if offer_name:
        return frappe.get_doc("Offer Response", offer_name)

    token = generate_offer_token()

    offer = frappe.new_doc("Offer Response")
    offer.candidate_application = candidate.name
    offer.offer_token = token
    offer.offer_status = "Pending"

    offer.designation = candidate.designation
    offer.joining_date = candidate.joining_date
    offer.annual_salary = candidate.annual_salary
    offer.probation_period = candidate.probation_period
    offer.location = candidate.office_location

    offer.insert(ignore_permissions=True)

    return offer
def get_offer_response_url(token):

    if not token:
        return "#"

    return (
        f"{frappe.utils.get_url()}/offer-response/new"
        f"?token={token}"
    )

def _send_offer_mail( docname, template_field, is_resend=False):

    candidate = frappe.get_doc(
        "Candidate Application",
        docname
    )
    if not candidate.annual_salary:
        frappe.throw("Candidate Annual Salary is required.")

    if not candidate.joining_date:
        frappe.throw("Candidate Joining Date is required.")

    if not candidate.probation_period:
        frappe.throw("Candidate Probation Period is required.")


    if not candidate.email:
        frappe.throw("Candidate Email is required.")

    template = candidate.get(template_field)

    if not template:
        frappe.throw("Please select Email Template.")


    settings = frappe.get_single(
        "Career Page Settings"
    )

    office = None

    if candidate.office_location:
        office = frappe.get_doc(
            "Location",
            candidate.office_location
        )

    # Create Offer Response if it doesn't exist
    offer_response = get_or_create_offer_response(candidate)

    

    # --------- Resend Logic --------- #

    if is_resend:

        if offer_response.offer_status != "Rejected":
            frappe.throw("Offer can only be resent after candidate has rejected the previous offer.")

        # Update Snapshot with latest offer details

        offer_response.designation = candidate.designation
        offer_response.joining_date = candidate.joining_date
        offer_response.annual_salary = candidate.annual_salary
        offer_response.probation_period = candidate.probation_period
        offer_response.location = candidate.office_location

        offer_response.offer_status = "Pending"
        offer_response.response_datetime = None
        offer_response.save(ignore_permissions=True)


        candidate.offer_status = "Pending"
        candidate.response_datetime = None
        candidate.current_stage = "Offer Letter Sent"
        candidate.save(ignore_permissions=True)

    # Generate Offer URL
    offer_response_url = get_offer_response_url(
        offer_response.offer_token
    )

        
    context = {
    "doc": candidate,
    "settings": settings,
    "office": office,
    "offer_response_url": offer_response_url,
    }

    subject, message = render_email(
        template,
        context
    )


    frappe.sendmail(
        recipients=[candidate.email],
        subject=subject,
        message=message,
        now=True
    )

    candidate.db_set(
        "current_stage",
        "Offer Letter Sent",
        update_modified=False
    )
    candidate.db_set(
    "last_offer_template",
    "revised_offer_email_template" if is_resend else "offer_email_template",
    update_modified=False
)



    return {
        "success": True,
        "message": "Offer Mail sent successfully."
    }
@frappe.whitelist()
def send_offer_mail(docname):
    return _send_offer_mail(
        docname=docname,
        template_field="offer_email_template",
        is_resend=False
    )
@frappe.whitelist()
def resend_offer_mail(docname):
    return _send_offer_mail(
        docname=docname,
        template_field="revised_offer_email_template",
        is_resend=True
    )


@frappe.whitelist(allow_guest=True)
def submit_offer_response(offer_token, candidate_application, response):

    if response not in ["Accepted", "Rejected"]:
        return {
            "success": False,
            "message": "Invalid Response."
        }

    offer = frappe.db.get_value(
        "Offer Response",
        {
            "offer_token": offer_token,
            "candidate_application": candidate_application
        },
        ["name", "offer_status"],
        as_dict=True
    )

    if not offer:
        return {
            "success": False,
            "message": "Invalid Offer Link."
        }

    if offer.offer_status != "Pending":
        return {
            "success": False,
            "message": f"You have already {offer.offer_status.lower()} this offer."
        }

    offer_doc = frappe.get_doc("Offer Response", offer.name)

    offer_doc.offer_status = response
    offer_doc.response_datetime = now_datetime()
    offer_doc.save(ignore_permissions=True)

    candidate = frappe.get_doc(
        "Candidate Application",
        candidate_application
    )

    candidate.offer_status = response
    candidate.response_datetime = now_datetime()

    if response == "Accepted":
        candidate.current_stage = "Offer Accepted"
    else: 
        candidate.current_stage = "Offer Rejected"
    candidate.save(ignore_permissions=True)


    return {
        "success": True,
        # "message": f"Offer {response} Successfully."
    }

@frappe.whitelist()
def get_offer_button_state(candidate):

    offer = frappe.db.get_value(
        "Offer Response",
        {
            "candidate_application": candidate
        },
        ["offer_status"],
        as_dict=True,
    )

    candidate_doc = frappe.db.get_value(
        "Candidate Application",
        candidate,
        ["last_offer_template"],
        as_dict=True,
    )

    last_template = (
        candidate_doc.last_offer_template
        if candidate_doc else None
    )

    # No Offer Yet
    if not offer:
        return {
            "send": True,
            "resend": False
        }

    # Candidate Accepted
    if offer.offer_status == "Accepted":
        return {
            "send": False,
            "resend": False
        }

    # Candidate Rejected
    if offer.offer_status == "Rejected":
        return {
            "send": False,
            "resend": True
        }

    # Pending after Initial Offer
    if (
        offer.offer_status == "Pending"
        and last_template == "offer_email_template"
    ):
        return {
            "send": False,
            "resend": False
        }

    # Pending after Revised Offer
    if (
        offer.offer_status == "Pending"
        and last_template == "revised_offer_email_template"
    ):
        return {
            "send": False,
            "resend": True
        }

    return {
        "send": True,
        "resend": False
    }

def is_offer_revised(candidate, offer):
    return any([
        str(candidate.designation or "").strip() != str(offer.designation or "").strip(),

        str(candidate.joining_date or "").strip() != str(offer.joining_date or "").strip(),

        str(candidate.annual_salary or "").strip() != str(offer.annual_salary or "").strip(),

        str(candidate.probation_period or "").strip() != str(offer.probation_period or "").strip(),

        str(candidate.office_location or "").strip() != str(offer.location or "").strip(),
    ])

@frappe.whitelist()
def get_offer_snapshot(candidate):
    offer = frappe.db.get_value(
        "Offer Response",
        {"candidate_application": candidate},
        "name"
    )

    if not offer:
        return {}

    offer = frappe.get_doc("Offer Response", offer)

    return {
        "designation": offer.designation,
        "joining_date": str(offer.joining_date or ""),
        "annual_salary": str(offer.annual_salary or ""),
        "probation_period": str(offer.probation_period or ""),
        "location": offer.location,
    }


@frappe.whitelist()
def get_agreement_email_template(template, doc):
    
    if isinstance(doc, str):
        doc = frappe.parse_json(doc)

    # --------------------------------
    # Use existing token only
    # Do NOT generate new token here
    # --------------------------------

    agreement_token = doc.get("agreement_token")

    if agreement_token:
        agreement_submit_url = (
            f"{frappe.utils.get_url()}/agreement/new"
            f"?token={agreement_token}"
        )
    else:
        agreement_submit_url = "#"

    # --------------------------------
    # Render Agreement Email
    # --------------------------------

    mail = render_template_body(
        template,
        {
            "doc": doc,
            "agreement_submit_url": agreement_submit_url,
        },
    )

    return {
        "mail": mail
    }
@frappe.whitelist()
def send_agreement(
    docname,
    upload_agreement=None,
    agreement_email_template=None,
    agreement_mail=None,
    agreement_email_manually_edited=0,
):
    # -------------------------
    # Fetch Candidate
    # -------------------------

    doc = frappe.get_doc(
        "Candidate Application",
        docname
    )

    # -------------------------
    # Latest Values From Form
    # -------------------------

    upload_agreement = upload_agreement or ""
    agreement_email_template = agreement_email_template or ""
    agreement_mail = agreement_mail or ""

    agreement_email_manually_edited = frappe.utils.cint(
        agreement_email_manually_edited
    )

    # -------------------------
    # Validation
    # -------------------------

    if not upload_agreement:
        frappe.throw(
            _("Please upload the Agreement before sending.")
        )

    if not doc.email:
        frappe.throw(
            _("Candidate Email is required.")
        )

    if not agreement_email_template:
        frappe.throw(
            _("Please select an Agreement Email Template.")
        )

    # -------------------------
    # Token
    # -------------------------

    agreement_token = get_or_create_token(
        doc,
        "agreement_token"
    )

    # NOTE:
    # get_or_create_token() doc.reload() karta hai.
    # Isliye form se aaye agreement values ko
    # local variables se hi use karenge.

    # -------------------------
    # Agreement Record
    # -------------------------

    agreement_name = frappe.db.get_value(
        "Agreement",
        {
            "candidate_application": doc.name
        },
        "name"
    )

    if agreement_name:
        agreement = frappe.get_doc(
            "Agreement",
            agreement_name
        )

        agreement.agreement_token = agreement_token
        agreement.agreement_status = "Pending"

        agreement.save(
            ignore_permissions=True
        )

    else:
        agreement = frappe.new_doc("Agreement")

        agreement.candidate_application = doc.name
        agreement.agreement_token = agreement_token
        agreement.agreement_status = "Pending"

        agreement.insert(
            ignore_permissions=True
        )

    # -------------------------
    # Agreement Submit URL
    # -------------------------

    agreement_submit_url = (
        f"{frappe.utils.get_url()}/agreement/new"
        f"?token={agreement_token}"
    )

    # -------------------------
    # Email Source
    # -------------------------

    email_source = (
        agreement_mail
        if agreement_email_manually_edited
        else None
    )

    # -------------------------
    # Render Email
    # -------------------------

    subject, message = render_email(
        agreement_email_template,
        {
            "doc": doc,
            "agreement_submit_url": agreement_submit_url,
        },
        email_source,
    )


    # -------------------------
    # Send Email
    # -------------------------

    frappe.sendmail(
        recipients=[doc.email],
        subject=subject,
        message=message
    )

    # -------------------------
    # Update Candidate
    # -------------------------

    # Form se aaye latest values ko token ke
    # doc.reload() ke baad document me wapas set karo.

    doc.upload_agreement = upload_agreement
    doc.agreement_email_template = agreement_email_template
    doc.agreement_email_manually_edited = (
        agreement_email_manually_edited
    )

    doc.agreement_mail = message
    doc.agreement_status = "Sent"
    doc.current_stage = "Agreement Sent"

    doc.save(
        ignore_permissions=True
    )

    return "Agreement Email Sent Successfully"

@frappe.whitelist(allow_guest=True)
def get_agreement_by_token(token):
    if not token:
        return {
            "valid": False,
            "message": "Invalid Agreement Link."
        }

    agreement = frappe.db.get_value(
        "Agreement",
        {"agreement_token": token},
        [
            "name",
            "candidate_application",
            "agreement_token",
            "agreement_status",
        ],
        as_dict=True,
    )

    if not agreement:
        return {
            "valid": False,
            "message": "Invalid or expired Agreement Link."
        }

    candidate = frappe.db.get_value(
        "Candidate Application",
        agreement.candidate_application,
        [
            "candidate_id",
            "upload_agreement",
            "agreement_status",
        ],
        as_dict=True,
    )

    if not candidate or not candidate.upload_agreement:
        return {
            "valid": False,
            "message": "Agreement is not available."
        }

    return {
        "valid": True,
        "candidate_application": agreement.candidate_application,
        "candidate_id": candidate.candidate_id,
        "agreement_token": agreement.agreement_token,
        "agreement_status": agreement.agreement_status,
    }

@frappe.whitelist(allow_guest=True)
def download_agreement(token, candidate_id=None):
    # -------------------------
    # Validate Token
    # -------------------------

    if not token or not candidate_id:
        frappe.throw(
            _("Invalid Agreement Link."),
            frappe.PermissionError
        )

    # -------------------------
    # Find Agreement
    # -------------------------

    candidate = frappe.db.get_value(
        "Candidate Application",
        {
            "agreement_token": token,
            "candidate_id": candidate_id,
        },
        ["name", "upload_agreement"],
        as_dict=True,
    )

    if not candidate:
        frappe.throw(
            _("Invalid or expired Agreement Link."),
            frappe.PermissionError
        )

    agreement = frappe.db.get_value(
        "Agreement",
        {
            "candidate_application": candidate.name
        },
        [
            
            "candidate_application",
            "agreement_status",
        ],
        as_dict=True,
    )
    if not agreement:
        frappe.throw(
            _("Agreement record not found."),
            frappe.PermissionError
        )

    # -------------------------
    # Get Agreement File URL
    # -------------------------

    file_url = candidate.upload_agreement

    if not file_url:
        frappe.throw(
            _("Agreement file not found.")
        )

    # -------------------------
    # Find File Document
    # -------------------------

    file_name = frappe.db.get_value(
        "File",
        {
            "file_url": file_url
        },
        "name"
    )

    if not file_name:
        frappe.throw(
            _("Agreement file record not found.")
        )

    # -------------------------
    # Get File
    # -------------------------

    file_doc = frappe.get_doc(
        "File",
        file_name
    )

    content = file_doc.get_content()

    # -------------------------
    # Download Response
    # -------------------------

    frappe.local.response.filename = file_doc.file_name
    frappe.local.response.filecontent = content
    frappe.local.response.type = "download"
@frappe.whitelist(allow_guest=True)
def acknowledge_agreement(token):
    # -------------------------
    # Validate Token
    # -------------------------

    if not token:
        frappe.throw(
            _("Invalid Agreement Link."),
            frappe.PermissionError
        )

    # -------------------------
    # Get Agreement
    # -------------------------

    agreement = frappe.db.get_value(
        "Agreement",
        {
            "agreement_token": token
        },
        [
            "name",
            "candidate_application",
            "agreement_status",
        ],
        as_dict=True,
    )

    if not agreement:
        frappe.throw(
            _("Invalid or expired Agreement Link."),
            frappe.PermissionError
        )

    # -------------------------
    # Already Acknowledged
    # -------------------------

    if agreement.agreement_status == "Accepted":
        return {
            "success": True,
            "message": "Agreement already acknowledged."
        }

    # -------------------------
    # Exact Server Timestamp
    # -------------------------

    acknowledged_at = frappe.utils.now_datetime()


    # -------------------------
    # Update Agreement
    # -------------------------

    agreement_doc = frappe.get_doc(
        "Agreement",
        agreement.name
    )

    agreement_doc.agreement_status = "Accepted"

    agreement_doc.save(
        ignore_permissions=True
    )

    # -------------------------
    # Update Candidate Application
    # -------------------------

    candidate = frappe.get_doc(
        "Candidate Application",
        agreement.candidate_application
    )

    candidate.acknowledge_datetime = acknowledged_at
    candidate.agreement_status = "Submitted"
    candidate.current_stage = "Agreement Signed"

    candidate.save(
        ignore_permissions=True
    )

    # -------------------------
    # Response
    # -------------------------

    return {
        "success": True,
        "acknowledge_datetime": str(acknowledged_at),
    }