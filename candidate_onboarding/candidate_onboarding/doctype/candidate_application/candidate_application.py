import frappe
import json
import secrets
from frappe import _
from frappe.utils import now_datetime
from frappe.model.document import Document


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
def send_assignment(docname): # Candidate Application me Send assignment / Resend Assignment call krta hai


    # databse se poora candidate application record lekar aata hai and result doc me store ho jata hai
    # then we can use doc.name, doc.email, doc.assignment_link etc.
    doc = frappe.get_doc("Candidate Application", docname)

    # -------------------------
    # Resend Assignment
    # -------------------------

    if doc.submitted_assignment:

        # Delete old Assignment Submission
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
            frappe.db.commit()

        frappe.errprint("OLD SUBMISSION = " + str(old_submission))

        exists = frappe.db.exists(
            "Assignment Submission",
            {
                "assignment_token": doc.assignment_token
            }
        )

        frappe.errprint("EXISTS AFTER DELETE = " + str(exists))

        # Clear submitted assignment
        doc.db_set("submitted_assignment", "")

        # Generate new token
        if not doc.assignment_token:
            doc.db_set(
                "assignment_token",
                secrets.token_urlsafe(32),
                update_modified=False
            )

            doc.reload()

    # -------------------------
    # Validation
    # -------------------------

    if not doc.assignment_link and not doc.assignment_attachment:
        frappe.throw(
            _("Please provide either Assignment Link or Assignment Attachment.")
        )

    if doc.assignment_link and doc.assignment_attachment:
        frappe.throw(
            _("Please provide only one assignment method (Link OR Attachment).")
        )

    if not doc.email:
        frappe.throw(_("Candidate Email is required."))

    if not doc.email_template:
        frappe.throw(_("Please select an Email Template."))

    # -------------------------
    # Assignment View URL
    # -------------------------

    assignment_url = "" # if assignment link use direct

    if doc.assignment_link:
        assignment_url = doc.assignment_link #if assignment attachment uska public url bnao

    elif doc.assignment_attachment:
        assignment_url = frappe.utils.get_url(doc.assignment_attachment)


    
    # candidate ko first time random token dena

    if not doc.assignment_token:
        doc.db_set(
            "assignment_token",
            secrets.token_urlsafe(32),
            update_modified=False
        )
        doc.reload()
    if not doc.assignment_token:
      frappe.throw(_("Unable to generate assignment token."))


    # Token generate hokar email me jata hai
    assignment_submit_url = (
        f"{frappe.utils.get_url()}/submit-assignment/new"
        f"?token={doc.assignment_token}"
)
    # -------------------------
    # Subject
    # -------------------------

    template = frappe.get_doc("Email Template", doc.email_template)

    subject = frappe.render_template(
        template.subject,
        {
            "doc": doc
        }
    )

    # -------------------------
    # Email Body
    # -------------------------

    if doc.email_manually_edited:
        email_source = doc.assignment_mail
    else:
        email_source = template.response_html

#     frappe.errprint({
#     "assignment_submit_url": assignment_submit_url,
#     "assignment_url": assignment_url,
# })

    message = frappe.render_template(
        email_source,
        {
            "doc": doc,
            "assignment_view_url": assignment_url,
            "assignment_submit_url": assignment_submit_url,
        }
    )
    # -------------------------
    # Send Mail
    # -------------------------

    frappe.sendmail(
        recipients=[doc.email],
        subject=subject,
        message=message
    )

    # -------------------------
    # Update Candidate Application
    # -------------------------

    doc.db_set("assignment_mail", message) # jo final mail gyi usko save kar deta hai database me
    doc.db_set("assignment_status", "Sent") # assignment status ko update krke Sent kar deta hai
    doc.db_set("current_stage", "Assignment Sent") # current stage update ho jati hai interview me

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

    template = frappe.get_doc(
        "Email Template",
        doc.document_email_template
    )

    subject = frappe.render_template(
        template.subject,
        {
            "doc": doc
        }
    )

    if doc.document_mail:
        email_source = doc.document_mail
    else:
        email_source = template.response_html

    message = frappe.render_template(
        email_source,
        {
            "doc": doc,
            "document_submit_url": document_submit_url
        }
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
    

    email_template = frappe.get_doc(
        "Email Template",
        template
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

    return {
        "success": True,
        "subject": frappe.render_template(
            email_template.subject,
            context
        ),
        "message": frappe.render_template(
            email_template.response_html,
            context
        )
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

def _send_offer_mail(docname, template_field, is_resend=False):

    candidate = frappe.get_doc(
        "Candidate Application",
        docname
    )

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

        
    email_template = frappe.get_doc(
        "Email Template",
        template
    )

    context = {
        "doc": candidate,
        "settings": settings,
        "office": office,
        "offer_response_url": offer_response_url,
    }

    subject = frappe.render_template(
        email_template.subject,
        context
    )

    message = frappe.render_template(
        email_template.response_html,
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


