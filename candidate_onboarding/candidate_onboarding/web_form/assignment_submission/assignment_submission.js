frappe.ready(function () {
	const params = new URLSearchParams(window.location.search);
	const token = params.get("token");

	if (token) {
		sessionStorage.setItem("assignment_token", token);
	}

	if (!token) {
		frappe.msgprint("Invalid Assignment Link.");
		return;
	}

	frappe.web_form.set_value("assignment_token", token);

	setTimeout(() => {
		render_assignment_file();
		check_assignment_status(token);
	}, 100);
});

function check_assignment_status(token) {
	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.check_assignment_status",

		args: {
			token: token,
		},

		callback: function (r) {
			if (!r.message || !r.message.valid) {
				return;
			}
			render_assignment_section(r.message);
			render_assignment_file();

			if (r.message.submitted) {
				// Upload UI hide
				$(".assignment-upload-box").hide();

				// Default Attach field hide
				$('[data-fieldname="assignment_file"]').hide();

				// Submit & Discard button hide
				$(".web-form-actions").hide();

				// Success Message
				$(".web-form-wrapper").append(`
					<div class="alert alert-success mt-4 assignment-submitted-message">
						<strong>Assignment already submitted.</strong><br>
						If HR requests a resubmission, you will receive another email.
					</div>
				`);
			}
		},
	});
}
function render_assignment_section(data) {
	let html = "";
	if (data.assignment_attachment) {
		const fileName = data.assignment_attachment.split("/").pop();
		html = `
			<div class = "assignment-view-box">
				<lable>Assignment</lable>

				<div class="assignment-file">
					<strong>${fileName}</strong>
					<div class = "mt-2">
					
						<a href="${data.assignment_attachment}"
								target="_blank"
								class="btn btn-default btn-sm">
								
								View
								</a>

						<a href="${data.assignment_attachment}"
							download
							class="btn btn-primary btn-sm">
							Downlaod
						</a>

					</div>
				</div>
			</div>
		
		`;
	} else if (data.assignment_link) {
		html = `
			<div class="assignment-view-box">
				<lable>Assignment</lable>

				<div class="assignment-file">

					<a href="${data.assignment_link}"
						target = "_blank"
						class="btn btn-primary"
					>
					Open Assignment
					</a>

				</div>
			</div>
		`;
	}
	$(".assignment-view-box").remove();

	const wrapper = $(`[data-fieldname="assignment_file"]`);
	wrapper.before(html);
}

function render_assignment_file() {
	const uploaded = frappe.web_form.get_value("assignment_file");

	const file_name = uploaded ? uploaded.split("/").pop() : "";

	const html = `
		<div class="custom-upload-ui">

			<div class="assignment-upload-box">

				<div class="upload-status ${uploaded ? "uploaded" : "not-uploaded"}">

					${
						uploaded
							? `<a href="${uploaded}" target="_blank" class="resume-link">${file_name}</a>`
							: "Not Uploaded"
					}

				</div>

				<button type="button" class="btn-upload">

					${uploaded ? "Remove" : "Upload"}

				</button>

				<input
					type="file"
					class="assignment-file-input"
					accept=".pdf,.doc,.docx,.zip"
					style="display:none;"
				/>

			</div>

		</div>
	`;

	const wrapper = $('[data-fieldname="assignment_file"]');

	const input_wrapper = wrapper.find(".control-input-wrapper");

	input_wrapper.find(".control-input").hide();

	input_wrapper.find(".custom-upload-ui").remove();

	input_wrapper.append(html);
	input_wrapper
		.find(".btn-upload")
		.off("click")
		.on("click", function () {
			const uploaded = frappe.web_form.get_value("assignment_file");

			if (uploaded) {
				frappe.web_form.set_value("assignment_file", "").then(() => {
					render_assignment_file();
				});
			} else {
				const file_input = input_wrapper.find(".assignment-file-input");

				file_input.trigger("click");

				file_input.off("change").on("change", function (e) {
					const file = e.target.files[0];

					if (!file) return;

					upload_assignment_file(file);

					$(this).val("");
				});
			}
		});
}

function upload_assignment_file(file) {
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
			if (r.message) {
				frappe.web_form.set_value("assignment_file", r.message.file_url).then(() => {
					render_assignment_file();

					frappe.show_alert({
						message: "Assignment uploaded successfully",
						indicator: "green",
					});
				});
			}
		},

		error: function () {
			frappe.msgprint("File upload failed.");
		},
	});
}
// Preserve token in "Submit another response" button
const interval = setInterval(() => {

	const token = sessionStorage.getItem("assignment_token");

	if ($(".new-btn").length && token) {

		$(".new-btn").attr(
			"href",
			`/submit-assignment/new?token=${token}`
		);

		clearInterval(interval);
	}

}, 200);