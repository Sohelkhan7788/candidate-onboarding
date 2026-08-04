frappe.ready(async function () {
	const token = frappe.utils.get_url_arg("token");

	// --------------------------------------------------
	// Direct URL without token
	// --------------------------------------------------

	if (!token) {
		show_invalid_page();
		return;
	}

	try {
		// --------------------------------------------------
		// Validate token + fetch Agreement
		// --------------------------------------------------

		const r = await frappe.call({
			method:
				"candidate_onboarding.candidate_onboarding.doctype." +
				"candidate_application.candidate_application." +
				"get_agreement_by_token",

			args: {
				token: token,
			},
		});

		const data = r.message;

		if (!data || !data.valid) {
			show_invalid_page(data?.message);
			return;
		}

		// --------------------------------------------------
		// Populate hidden Web Form fields
		// --------------------------------------------------

		await frappe.web_form.set_value("candidate_application", data.candidate_application);

		await frappe.web_form.set_value("agreement_token", data.agreement_token);

		await frappe.web_form.set_value("agreement_status", data.agreement_status);

		// --------------------------------------------------
		// Render Candidate UI
		// --------------------------------------------------

		render_agreement_ui(token, data);
	} catch (error) {
		console.error("Agreement Web Form Error:", error);

		show_invalid_page();
	}
});function render_agreement_ui(token, data) {
	// --------------------------------------------------
	// Hide Default Web Form Fields + Actions
	// --------------------------------------------------

	$(".web-form-container .form-group").hide();
	$(".web-form-actions").hide();

	// Prevent duplicate custom UI
	$(".agreement-action-container").remove();

	// --------------------------------------------------
	// Find Agreement Heading
	// --------------------------------------------------

	const agreement_heading = $(".web-form-container")
		.find("h1, h2, h3")
		.filter(function () {
			return $(this).text().trim() === "Agreement";
		})
		.first();

	if (!agreement_heading.length) {
		console.error("Agreement heading not found.");
		return;
	}

	// --------------------------------------------------
	// Find Actual Agreement Card
	// --------------------------------------------------

	let agreement_card = agreement_heading.closest(".web-form, .web-form-container");

	if (!agreement_card.length) {
		agreement_card = agreement_heading.parent().parent();
	}

	// Custom class for CSS
	agreement_card.addClass("custom-agreement-card");

	// --------------------------------------------------
	// Find Inner Content Area
	// --------------------------------------------------

	let content_area = agreement_heading.parent();

	content_area.addClass("agreement-content-area");

	// --------------------------------------------------
	// Custom Agreement UI
	// --------------------------------------------------

	const url =
		"/api/method/" +
		"candidate_onboarding.candidate_onboarding.doctype." +
		"candidate_application.candidate_application." +
		"download_agreement" +
		"?token=" +
		encodeURIComponent(token) +
		"&candidate_id=" +
		encodeURIComponent(data.candidate_id);
	const html = `
		<div class="agreement-action-container">

			<!-- Row 1 : Download LEFT -->
			<div class="agreement-row agreement-download-row">

				<a
					href="${url}"
					target="_blank"
					class="btn btn-primary btn-download-agreement"
				>
					Download Agreement
				</a>

			</div>


			<!-- Row 2 : Acknowledge RIGHT -->
			<div class="agreement-row agreement-acknowledge-row">

				<button
					type="button"
					class="btn btn-primary btn-acknowledge-agreement"
					${data.agreement_status === "Accepted" ? "disabled" : ""}
				>
					${data.agreement_status === "Accepted" ? "Acknowledged" : "Acknowledge"}
				</button>

			</div>

		</div>
	`;

	// --------------------------------------------------
	// Insert UI
	// --------------------------------------------------

	content_area.append(html);

	agreement_card.find("hr").hide();

	content_area
		.find(".btn-acknowledge-agreement")
		.off("click")
		.on("click", function () {
			acknowledge_agreement(token);
		});

}
function acknowledge_agreement(token) {
	frappe.confirm(
		"Have you reviewed the agreement and want to acknowledge it?",

		async function () {
			const button = $(".btn-acknowledge-agreement");

			button.prop("disabled", true);

			try {
				const r = await frappe.call({
					method:
						"candidate_onboarding.candidate_onboarding.doctype." +
						"candidate_application.candidate_application." +
						"acknowledge_agreement",

					args: {
						token: token,
					},

					freeze: true,
					freeze_message: "Acknowledging Agreement...",
				});

				if (!r.message || !r.message.success) {
					button.prop("disabled", false);
					return;
				}

				button.text("Acknowledged").prop("disabled", true);

				frappe.msgprint(r.message.message);
			} catch (error) {
				console.error("Agreement acknowledgement error:", error);

				button.prop("disabled", false);
			}
		},
	);
}
function show_invalid_page(message) {
	$(".web-form-container").html(`
		<div class="agreement-invalid-page">

			<h3>
				Invalid Agreement Link
			</h3>

			<p>
				${message || "This agreement link is invalid or no longer available."}
			</p>

		</div>
	`);
}
