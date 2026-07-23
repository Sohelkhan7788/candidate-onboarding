frappe.ready(function () {
	
	render_resume();

	setTimeout(() => {
		const from_picker = frappe.web_form.fields_dict.intership_from_date?.datepicker;

		if (from_picker) {
			from_picker.update({
				minDate: new Date(),
			});
		}

		const to_picker = frappe.web_form.fields_dict.internship_to_date?.datepicker;

		if (to_picker) {
			to_picker.update({
				minDate: new Date(),
			});
		}
	}, 500);

	frappe.web_form.on("intership_from_date", (field, value) => {
		if (!value) return;

		const to_picker = frappe.web_form.fields_dict.internship_to_date?.datepicker;

		if (to_picker) {
			to_picker.update({
				minDate: frappe.datetime.str_to_obj(value),
			});
		}
	});


	frappe.call({
		method: "candidate_onboarding.api.get_career_page_settings",
		callback: function (r) {
			if (!r.message) return;

			let s = r.message;

			$("main.container").before(`
    <div class="job-header" style="background:${s.background_color};">
        <div class="container">
            <img src="${s.company_logo}" class="job-logo">
        </div>
    </div>
`);
		},
	});

	// ==========================
	// Job Details
	// ==========================

	
	const picker = frappe.web_form.fields_dict.intership_from_date.datepicker;

	console.log(typeof picker.update);
	console.log(typeof picker.setOptions);
	console.log(typeof picker.selectDate);
	console.log(
		Object.getOwnPropertyNames(
			Object.getPrototypeOf(frappe.web_form.fields_dict.intership_from_date.datepicker),
		),
	);
	
	const params = new URLSearchParams(window.location.search);
	const job = params.get("job");

	if (!job) return;

	frappe.call({
		method: "candidate_onboarding.api.get_job_details",
		args: {
			job: job,
		},
		callback: function (r) {
			if (!r.message) return;

			let d = r.message;

			frappe.web_form.set_value("job_id", d.job_id);
			frappe.web_form.set_value("designation", d.designation);
			frappe.web_form.set_value("function", d.function);
			frappe.web_form.set_value("location", d.location);
			frappe.web_form.set_value("education", d.education);
			frappe.web_form.set_value("experience_level", d.experience_level);
			frappe.web_form.set_value("member_type", d.member_type);
		},
	});
});
function render_resume() {
	const uploaded = frappe.web_form.get_value("resume");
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
                    class="resume-file-input"
                    accept=".pdf,.doc,.docx"
                    style="display:none;"
                >

			</div>
		</div>
	`;

	const wrapper = $('[data-fieldname="resume"]');
	const input_wrapper = wrapper.find(".control-input-wrapper");

	// Hide default attach UI
	input_wrapper.hide();

	// Remove old custom UI
	wrapper.find(".custom-upload-ui").remove();

	// Add custom UI
	wrapper.append(html);

	// Button events
	wrapper
		.find(".btn-upload")
		.off("click")
		.on("click", function (e) {
			e.preventDefault();
			e.stopPropagation();
			e.stopImmediatePropagation();
			if (uploaded) {
				frappe.web_form.set_value("resume", "").then(() => {
					render_resume();

					frappe.show_alert({
						message: "Resume removed successfully",
						indicator: "orange",
					});
				});
			} else {
				const file_input = wrapper.find(".resume-file-input");

				file_input.off("change");
				file_input.on("change", function (e) {
					const file = e.target.files[0];

					if (!file) {
						this.value = "";
						return;
					}
					upload_resume(file);

					// same file dobara select krne ke liye

					this.val("");
				});
				// Explorer open
				file_input[0].click();
			}
		});
}
function upload_resume(file) {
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
				frappe.web_form.set_value("resume", r.message.file_url).then(() => {
					render_resume();
					frappe.show_alert({
						message: "Resume uploaded successfully",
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
