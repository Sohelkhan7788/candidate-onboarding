
// frappe.ready(function () {
// 	const params = new URLSearchParams(window.location.search);
// 	const job = params.get("job");
// 	if (!job) return;

// 	frappe.call({
// 		method: "frappe.client.get",
// 		args: {
// 			doctype: "Job Open",
// 			name: job,
// 		},
// 		callback: function (r) {
// 			if (!r.message) return;

// 			let d = r.message;
// 			frappe.web_form.set_value("job_id", d.job_id);
// 			frappe.web_form.set_value("designation", d.designation);
// 			frappe.web_form.set_value("function", d.function);
// 			frappe.web_form.set_value("location", d.location);
// 			frappe.web_form.set_value("education", d.education);
// 			frappe.web_form.set_value("experience_level", d.experience_level);
// 			frappe.web_form.set_value("member_type", d.member_type);
// 		},
// 	});
// });
