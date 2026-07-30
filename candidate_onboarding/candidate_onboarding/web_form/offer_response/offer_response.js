frappe.ready(function () {
	$(".web-form-actions").hide();

	const token = new URLSearchParams(window.location.search).get("token");

	if (token) {
		sessionStorage.setItem("offer_token", token);
	}

	if (!token) {
		frappe.msgprint(__("Invalid Offer Link."));
		return;
	}

	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.validate_offer_token",
		args: {
			token: token,
		},
		callback(r) {
			if (!r.message || !r.message.valid) {
				frappe.msgprint(r.message?.message || __("Invalid Offer Link."));
				return;
			}

			frappe.web_form.set_value("offer_token", token);
			frappe.web_form.set_value("candidate_application", r.message.candidate_application);
			frappe.web_form.set_value("offer_response", r.message.offer_response);

			frappe.web_form.set_value("candidate_name", r.message.candidate_name);
			frappe.web_form.set_value("designation", r.message.designation);
			frappe.web_form.set_value("function", r.message.function);
			frappe.web_form.set_value("location", r.message.location);
			frappe.web_form.set_value("education", r.message.education);

			frappe.web_form.set_value("joining_date", r.message.joining_date);
			frappe.web_form.set_value("annual_salary", r.message.annual_salary);
			frappe.web_form.set_value("probation_period", r.message.probation_period);

			// Remove old message if any
			$(".offer-response-message").remove();

			// Already Accepted / Rejected
			if (r.message.offer_status !== "Pending") {
				render_offer_status(r.message.offer_status);
				return;
			}

			// Pending -> Show Buttons
			if (!$(".offer-actions").length) {
				const buttons = `
					<div class="offer-actions mt-4" style="display:flex; justify-content:flex-end; gap:10px;">
						<button type="button" class="btn btn-success btn-accept">
							Accept Offer
						</button>

						<button type="button" class="btn btn-danger btn-reject">
							Reject Offer
						</button>
					</div>
				`;

				$(buttons).insertAfter(".web-form-body");
			}
		},
	});

	// Accept
	$(document).on("click", ".btn-accept", function (e) {
		e.preventDefault();
		e.stopPropagation();

		if (!confirm("Are you sure you want to accept this offer?")) {
			return false;
		}

		submit_offer_response("Accepted");

		return false;
	});

	// Reject
	$(document).on("click", ".btn-reject", function (e) {
		e.preventDefault();
		e.stopPropagation();

		if (!confirm("Are you sure you want to reject this offer?")) {
			return false;
		}

		submit_offer_response("Rejected");

		return false;
	});
});

function submit_offer_response(response) {
	const offer_token = new URLSearchParams(window.location.search).get("token");

	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.submit_offer_response",

		args: {
			offer_token: offer_token,
			candidate_application: frappe.web_form.get_value("candidate_application"),
			response: response,
		},

		freeze: true,
		freeze_message: __("Submitting Response..."),

		callback: function (r) {
			if (!r.message || !r.message.success) {
				if (r.message.message.includes("accepted")) {
					render_offer_status("Accepted");
				} else if (r.message.message.includes("rejected")) {
					render_offer_status("Rejected");
				} else {
					frappe.msgprint(r.message.message);
				}

				return;
			}

			frappe.msgprint(r.message.message);

			render_offer_status(response);
		},
	});
}

function render_offer_status(status) {
	const alertClass = status === "Accepted" ? "alert-success" : "alert-warning";

	const message =
		status === "Accepted"
			? `
			<strong>Offer letter accepted.</strong><br>
			Thank you for accepting the offer.<br>
			Our HR team will contact you shortly.
		`
			: `
			<strong>Offer letter rejected.</strong><br>
			Your response has been recorded.
		`;

	// Remove everything except heading
	$(".web-form-body").html(`
		<div class="offer-response-message alert ${alertClass}">
			${message}
		</div>
	`);

	$(".offer-actions").remove();
	$(".web-form-actions").hide();
}
const interval = setInterval(() => {
	const token = sessionStorage.getItem("offer_token");

	if ($(".new-btn").length && token) {
		$(".new-btn").attr("href", `/offer-response/new?token=${token}`);

		clearInterval(interval);
	}
}, 200);
