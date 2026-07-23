// Copyright (c) 2026, sohel khan and contributors
// For license information, please see license.txt

frappe.ui.form.on("Job Application", {

    validate(frm) {
        if (frm.doc.mobile_number.length != 10) {
            frappe.throw("Mobile Number must be 10 digits");
        }

        if (frm.doc.email) {
            const email_regex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!email_regex.test(frm.doc.email)) {
                frappe.throw("Invalid Email Address");
            }
        }
    }

});


