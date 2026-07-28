
frappe.ready(function () {

	
	const params = new URLSearchParams(window.location.search);

	const token = params.get("token");

	if (token) {
		sessionStorage.setItem("document_token", token);
	}

	if (!token) {
		frappe.msgprint("Invalid Document Link");
		return;
	}

	frappe.web_form.set_value("document_token", token);

	get_required_documents(token);

	// Hide default Web Form buttons
$(".web-form-footer").hide();



// Intercept Web Form Submit
});
function get_required_documents(token) {
	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.get_required_documents",
		
		args: {
			token: token,
		},

		callback: function (r) {
			if (!r.message || !r.message.valid) {
				frappe.msgprint("Invalid Link");
				return;
			}
			
			
			// Hidden Fields
			frappe.web_form.set_value("candidate_application", r.message.candidate_application);
			
			frappe.web_form.set_value("document_json", r.message.document_json);
			
			frappe.web_form.set_value("status", r.message.status);
			
			// Candidate Details
			frappe.web_form.set_value("candidate_id", r.message.candidate_id);
			frappe.web_form.set_value("candidate_name", r.message.candidate_name);
			frappe.web_form.set_value("designation", r.message.designation);
			frappe.web_form.set_value("function", r.message.function);
			frappe.web_form.set_value("location", r.message.location);
			frappe.web_form.set_value("education", r.message.education);
			
			// One Time Submit
			if (r.message.already_submitted) {
				[
					"candidate_id",
					"candidate_name",
					"designation",
					"function",
					"location",
					"education",
				].forEach((fieldname) => {
					$(frappe.web_form.fields_dict[fieldname].wrapper).hide();
				});
				const wrapper = frappe.web_form.fields_dict.required_documents.wrapper;

				$(wrapper).find("textarea").hide();

				$(wrapper).find(".required-documents-ui").remove();

				$(wrapper).append(`
		<div class="required-documents-ui">

			<div class="alert alert-success mt-3">

				<strong>Documents already submitted.</strong>

				<br>

				If HR requests a resubmission, you will receive another email.

			</div>

		</div>
	`);

				$(".web-form-footer").hide();

				return;
			}
			// Render Documents
			const documents = JSON.parse(r.message.document_json || "[]");

			renderd_required_documents(documents);
		},
	});
}
// API se ek documents aa rhe hai jo ki array of object hai like this documents = [{},{},{}]

function renderd_required_documents(documents) {
	const status = frappe.web_form.get_value("status");

let html = `
<div class="documents-grid">
`;

documents.forEach(function (doc) {
	html += `
	<div class="document-card">

		<div class="document-left">

			<div class="document-title">
				${doc.document}
				${doc.mandatory ? `<span class="mandatory-star">*</span>` : ""}
			</div>

		</div>

		<div class="document-right">

			${
				doc.file_url
					? `
						${
							doc.submitted
								? `
								<span class="document-status available">
									✅ Available
								</span>
								`
								: ""
						}

						<div class="document-actions">

						   ${
								!doc.submitted && doc.file_url
									? `
                <a
                    href="${doc.file_url}"
                    target="_blank"
                    class="uploaded-file-link"
                >
                    📄 ${doc.file_url.split("/").pop()}
                </a>
            `
									: ""
							}

							${
								!doc.submitted
									? `
									<button
										type="button"
										class="btn btn-dark btn-sm btn-upload-document"
										data-document="${doc.document}"
									>
										Upload Again
									</button>

									<input
										type="file"
										class="document-upload"
										data-document="${doc.document}"
										style="display:none;"
									>
									`
									: ""
							}

						</div>
					`
					: `
						<button
							type="button"
							class="btn btn-primary btn-sm btn-upload-document"
							data-document="${doc.document}"
						>
							Upload
						</button>

						<input
							type="file"
							class="document-upload"
							data-document="${doc.document}"
							style="display:none;"
						>
					`
			}

		</div>

	</div>
	`;
});

html += `
</div>
`;

	// Show submit button only if status is not Completed
	if (status !== "Completed") {
		html += `
			<div class="text-end mt-4">
				<button
					type="button"
					class="btn btn-dark float-right"
					id="btn-submit-documents"
				>
					Submit
				</button>
			</div>
		`;
	}

	const wrapper = frappe.web_form.fields_dict.required_documents.wrapper;

	// Hide textarea
	$(wrapper).find("textarea").hide();

	// Remove old UI
	$(wrapper).find(".required-documents-ui").remove();

	// Inject new UI
	$(wrapper).append(`
		<div class="required-documents-ui">
			${html}
		</div>
	`);

	// Upload button click
	$(wrapper)
		.find(".btn-upload-document")
		.off("click")
		.on("click", function () {
			$(this).siblings(".document-upload").trigger("click");
		});

	// File selected
	$(wrapper)
		.find(".document-upload")
		.off("change")
		.on("change", function (e) {
			const file = e.target.files[0];

			if (!file) {
				return;
			}

			const document_name = $(this).data("document");

			upload_document(file, document_name);

			$(this).val("");
		});

	// Remove file
	$(wrapper)
		.find(".btn-remove-file")
		.off("click")
		.on("click", function () {
			const document_name = $(this)
				.closest(".document-right")
				.find(".document-upload")
				.data("document");

			frappe.call({
				method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.remove_uploaded_document",

				args: {
					token: frappe.web_form.get_value("document_token"),
					document_name: document_name,
				},

				callback: function (r) {
					if (!r.message || !r.message.success) {
						frappe.msgprint("Unable to remove document.");
						return;
					}

					frappe.web_form.set_value("document_json", r.message.document_json);

					renderd_required_documents(JSON.parse(r.message.document_json || "[]"));

					frappe.show_alert({
						message: `${document_name} removed successfully`,
						indicator: "green",
					});
				},
			});
		});
}

function upload_document(file, document_name) {
	let form_data = new FormData();
	
	form_data.append("file", file);
	form_data.append("is_private", 0);
	
	$.ajax({
		url: "/api/method/upload_file",
		type: "POST",
		data: form_data,
		processData: false,
		contentType: false,
		headers: {
			"X-Frappe-CSRF-Token": frappe.csrf_token,
		},

		success: function (r) {
			if (!r.message) {
				frappe.msgprint("File Upload Failed.");
				return;
			}

			// Upload hone ke baad database me file_url save karo
			save_uploaded_document(document_name, r.message.file_url);
		},
		
		error: function () {
			frappe.msgprint("File Upload Failed.");
		},
	});
}

function save_uploaded_document(document_name, file_url) {
	const token = frappe.web_form.get_value("document_token");

	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.save_uploaded_document",
		
		args: {
			token: token,
			document_name: document_name,
			file_url: file_url,
		},

		callback: function (r) {
			if (!r.message || !r.message.success) {
				frappe.msgprint("Unable to save document.");
				return;
			}

			// Hidden fields update
			frappe.web_form.set_value("document_json", r.message.document_json);
			
			if (r.message.status) {
				frappe.web_form.set_value("status", r.message.status);
			}
			
			// Latest JSON se UI re-render
			renderd_required_documents(JSON.parse(r.message.document_json || "[]"));

			frappe.show_alert({
				message: `${document_name} uploaded successfully`,
				indicator: "green",
			});
		},
	});
}
// Preserve token in "Submit another response"
const interval = setInterval(() => {
	const token = sessionStorage.getItem("document_token");

	if ($(".new-btn").length && token) {
		$(".new-btn").attr(
			"href",
			`/submit-documents/new?token=${token}`
		);
		
		clearInterval(interval);
	}
}, 200);
		$(document).on("click", "#btn-submit-documents", function () {
			frappe.call({
				method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.submit_uploaded_documents",
		
				args: {
					token: frappe.web_form.get_value("document_token"),
				},
		
				freeze: true,
				freeze_message: "Submitting Documents...",
		
				callback: function (r) {
					if (!r.message || !r.message.success) {
						frappe.msgprint("Unable to submit documents.");
						return;
					}
					frappe.web_form.set_value("status", "Completed");
					// frappe.msgprint({
					// 	title: "Success",
					// 	message: "Documents submitted successfully.",
					// 	indicator: "green",
					// });
		
					window.location.reload();
				},
			});
		});