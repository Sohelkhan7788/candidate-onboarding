from warnings import filters

import frappe
def get_context(context):
    context.settings = frappe.get_single("Career Page Settings")

    context.title = "Careers"

    filters = {
        "publish": 1,
        "status": "Open"
    }
    location = frappe.form_dict.get("location")
    designation = frappe.form_dict.get("designation")
    function = frappe.form_dict.get("function")
    experience = frappe.form_dict.get("experience_level")
    education = frappe.form_dict.get("education")
    if location:
        filters["location"] = location
    if designation:
        filters["designation"] = designation
    if function:
        filters["function"] = function
    if experience:
        filters["experience_level"] = experience
    if education:
        filters["education"] = education
    context.jobs = frappe.get_all(
        "Job Open",
        filters=filters,
        fields=["name",
                "designation",
                "location",
                "experience_level",
                "function",
                "education",
                ]
    )
    context.locations = frappe.get_all(
        "Job Open",
        pluck="location",
        distinct=True,
    )
    context.designations = frappe.get_all(
        "Job Open",
        pluck="designation",
        distinct=True,
    )
    context.functions = frappe.get_all(
        "Job Open",
        pluck="function",
        distinct=True,
    )
    context.experiences = frappe.get_all(
        "Job Open",
        pluck="experience_level",
        distinct=True,
    )
    context.educations = frappe.get_all(
        "Job Open",
        pluck="education",
        distinct=True,
    )
