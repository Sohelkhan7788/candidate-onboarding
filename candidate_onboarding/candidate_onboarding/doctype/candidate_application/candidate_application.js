let is_auto_rendering = false;
let is_document_auto_rendering = false;
let offer_snapshot = null;
let is_agreement_auto_rendering = false;
frappe.ui.form.on("Candidate Application", {
	refresh(frm) { 
		frm.set_df_property("acknowledge_datetime", "hidden", !frm.doc.acknowledge_datetime);
		// Hide Left Sidebar
		frm.page.wrapper.find(".layout-side-section").hide();

		// Make Main Section Full Width
		frm.page.wrapper.find(".layout-main-section").css({
			width: "100%",
			"max-width": "100%",
			flex: "1 1 100%",
		});

		// Hide Comments & Activity Section
		frm.page.wrapper.find(".form-footer").hide();

		render_journey(frm);
		render_assignment(frm);
		render_interview_panel(frm);
		render_resume(frm);
		render_assignment_action(frm);

		toggle_assignment_fields(frm);

		toggle_submitted_assignment(frm);
		render_submitted_assignment(frm);

		render_document(frm);
		render_submitted_documents(frm);

		render_agreement(frm);
		render_send_button(frm);
		render_agreement_send_button(frm);

		fetch_candidate(frm);
		const field = frm.get_field("joining_date");

		if (field && field.datepicker) {
			field.datepicker.update({
				minDate: frappe.datetime.str_to_obj(frappe.datetime.get_today()),
			});
		}

		// ---------------- Assignment Email ----------------

		if (!frm.doc.email_template) {
			frm.set_value("email_template", "Assignment mail").then(() => {
				render_assignment_email(frm);
			});
		} else if (!frm.doc.assignment_mail && !frm.doc.email_manually_edited) {
			render_assignment_email(frm);
		}

		// ---------------- Document Email ----------------

		if (!frm.doc.document_email_template) {
			frm.set_value("document_email_template", "Document Collection Email").then(() => {
				render_document_email(frm);
			});
		} else if (!frm.doc.document_mail && !frm.doc.document_email_manually_edited) {
			render_document_email(frm);
		}

		// ---------------- Offer Email ----------------

		if (!frm.doc.offer_email_template) {
			frm.set_value("offer_email_template", "Offer Email");
		}

		if (!frm.doc.revised_offer_email_template) {
			frm.set_value("revised_offer_email_template", "Revised Offer Letter");
		}

		load_offer_snapshot(frm);

		if (!frm.doc.agreement_email_template) {
			frm.set_value("agreement_email_template", "Agreement Email").then(() => {
				render_agreement_email(frm);
			});
		} else if (!frm.doc.agreement_mail && !frm.doc.agreement_email_manually_edited) {
			render_agreement_email(frm);
		}
	},

	offer_email_template(frm) {
		render_current_offer_template(frm);
	},
	revised_offer_email_template(frm) {
		render_current_offer_template(frm);
	},

	joining_date(frm) {
		render_current_offer_template(frm);
	},

	annual_salary(frm) {
		render_current_offer_template(frm);
	},

	probation_period(frm) {
		render_current_offer_template(frm);
	},

	office_location(frm) {
		render_current_offer_template(frm);
	},

	designation(frm) {
		render_current_offer_template(frm);
	},

	// ---------------- Assignment ----------------

	assignment_link(frm) {
		toggle_assignment_fields(frm);
		render_assignment_action(frm);
		if (frm.doc.email_manually_edited) {
			update_assignment_button(frm);
		} else {
			render_assignment_email(frm);
		}
	},

	assignment_attachment(frm) {
		toggle_assignment_fields(frm);
		render_assignment_action(frm);
		render_assignment(frm);
		if (frm.doc.email_manually_edited) {
			update_assignment_button(frm);
		} else {
			render_assignment_email(frm);
		}
	},

	email_template(frm) {
		frm.set_value("email_manually_edited", 0);

		render_assignment_email(frm);
	},

	assignment_mail(frm) {
		if (is_auto_rendering) {
			return;
		}

		if (!frm.doc.email_manually_edited) {
			frm.set_value("email_manually_edited", 1);
		}
	},

	// ---------------- Document Collection ----------------

	document_email_template(frm) {
		frm.set_value("document_email_manually_edited", 0);

		render_document_email(frm);
	},

	document_mail(frm) {
		if (is_document_auto_rendering) {
			return;
		}

		if (!frm.doc.document_email_manually_edited) {
			frm.set_value("document_email_manually_edited", 1);
		}
	},
	agreement_email_template(frm) {
		frm.set_value("agreement_email_manually_edited", 0);
		render_agreement_email(frm);
	},

	agreement_mail(frm) {
		if (is_agreement_auto_rendering) {
			return;
		}

		if (!frm.doc.agreement_email_manually_edited) {
			frm.set_value("agreement_email_manually_edited", 1);
		}
	},
	
});
function render_journey(frm) {
	const stages = [
		"Application Received",
		"Assignment",
		"Interview",
		"Collect Documents",
		"Offer Letter",
		"Agreement",
		"Pre Onboarding",
		"Final Onboarding",
	];

	const stageMapping = {
		"Application Received": { card: "Application Received", color: "green" },

		"Assignment Sent": { card: "Assignment", color: "orange" },
		"Assignment Submitted": { card: "Assignment", color: "green" },

		"Interview Scheduled": { card: "Interview", color: "orange" },
		"Interview Completed": { card: "Interview", color: "green" },

		"Documents Requested": { card: "Collect Documents", color: "orange" },
		"Documents Submitted": { card: "Collect Documents", color: "green" },

		"Offer Letter Sent": { card: "Offer Letter", color: "orange" },
		"Offer Accepted": { card: "Offer Letter", color: "green" },

		"Agreement Sent": { card: "Agreement", color: "orange" },
		"Agreement Signed": { card: "Agreement", color: "green" },

		"Pre Onboarding Started": { card: "Pre Onboarding", color: "orange" },
		"Pre Onboarding Completed": { card: "Pre Onboarding", color: "green" },

		"Final Onboarding Started": { card: "Final Onboarding", color: "orange" },
		"Employee Onboarded": { card: "Final Onboarding", color: "green" },
	};

	const current = stageMapping[frm.doc.current_stage] || {
		card: "Application Received",
		color: "green",
	};

	const currentCard = current.card;
	const currentColor = current.color;
	const currentIndex = stages.indexOf(currentCard);

	let html = `<div class="journey-container">`;

	stages.forEach((stage, index) => {
		let cls = "pending";

		// Application Received hamesha green
		if (stage === "Application Received") {
			cls = "completed";
		}
		// Previous stages green
		else if (index < currentIndex) {
			cls = "completed";
		}
		// Current stage
		else if (index === currentIndex) {
			if (currentColor === "orange") {
				cls = "active";
			} else {
				cls = "completed";
			}
		}

		html += `
			<div class="journey-card ${cls}">
				<div class="step-number">${index + 1}</div>
				<div class="step-title">${stage}</div>
			</div>
		`;

		// Connector Line
		if (index !== stages.length - 1) {
			let line_class = "pending-line";

			// Application Received ke baad wali line hamesha green
			if (index === 0) {
				line_class = "completed-line";
			} else if (index < currentIndex) {
				line_class = "completed-line";
			} else if (index === currentIndex && currentColor === "green") {
				line_class = "completed-line";
			}

			html += `<div class="journey-line ${line_class}"></div>`;
		}
	});

	html += `</div>`;

	frm.fields_dict.journey_html.$wrapper.html(html);
}

function render_assignment(frm) {
	const uploaded = frm.doc.assignment_attachment; // Ye database se value leta hai

	// url ko / basis pe array me store krta hai and .pop() is used return last element
	// so file name is assignment.pdf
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
					accept=".pdf, .doc, .docx"
					style= "display:none;"
				/>
			</div>

		</div>
	`;

	// ye frappe ka wrapper used to find the html of any field
	const wrapper = frm.fields_dict.assignment_attachment.$wrapper;

	// ye field ke andar ka actual input area hota hai
	const input_wrapper = wrapper.find(".control-input-wrapper");

	// Hide original field
	input_wrapper.find(".control-input").hide();

	// Remove old custom UI
	input_wrapper.find(".custom-upload-ui").remove();

	// Append new UI
	input_wrapper.append(html);

	// Button Click
	input_wrapper
		.find(".btn-upload")
		.off("click")
		.on("click", function () {
			// check file already uploaded or not
			if (uploaded) {
				remove_file(frm, "assignment_attachment", () => {
					render_assignment(frm);

					toggle_assignment_fields(frm);

					render_assignment_action(frm);

					if (frm.doc.email_manually_edited) {
						update_assignment_button(frm);
					} else {
						render_assignment_email(frm);
					}
				});
			} else {
				const file_input = input_wrapper.find(".resume-file-input");
				file_input.trigger("click");

				file_input.off("change").on("change", function (e) {
					const file = e.target.files[0];

					if (!file) return;

					upload_file(frm, file, "assignment_attachment", () => {
						render_assignment(frm);

						toggle_assignment_fields(frm);

						render_assignment_action(frm);

						if (frm.doc.email_manually_edited) {
							update_assignment_button(frm);
						} else {
							render_assignment_email(frm);
						}
					});

					// same file dobara select krne ke liye

					$(this).val("");
				});
			}
		});
}

function render_assignment_email(frm) {
	if (!frm.doc.email_template) {
		return;
	}

	let assignment_submit_url = "";

	if (frm.doc.assignment_token) {
		assignment_submit_url =
			window.location.origin + "/submit-assignment/new?token=" + frm.doc.assignment_token;
	}

	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.get_email_template",

		args: {
			template: frm.doc.email_template,
			doc: frm.doc,
			assignment_link: frm.doc.assignment_link || "",
			assignment_attachment: frm.doc.assignment_attachment || "",
			assignment_submit_url: assignment_submit_url,
		},

		callback: function (r) {
			if (!r.message) {
				return;
			}

			is_auto_rendering = true;

			frm.set_value("assignment_mail", r.message).then(() => {
				is_auto_rendering = false;
				update_assignment_button(frm);
			});
		},
	});
}

function toggle_assignment_fields(frm) {
	if (frm.doc.assignment_link) {
		// Link diya hai → Upload UI hide
		frm.toggle_display("assignment_link", true);
		frm.fields_dict.assignment_attachment.$wrapper.hide();
	} else {
		// Link nahi hai → Upload UI show
		frm.fields_dict.assignment_attachment.$wrapper.show();

		// Agar attachment uploaded hai to Link hide
		frm.toggle_display("assignment_link", !frm.doc.assignment_attachment);
	}

	frm.refresh_field("assignment_link");
}

function render_interview_panel(frm) {
	const html = `
     <div class="interview-header">

            <button class="btn btn-default btn-sm" id="download_cas">
                Download CAS Template
            </button>

            <button class="btn btn-primary btn-sm" id="add_interview">
                + Add Interview
            </button>

        </div>

        <div class="interview-table">

            <table>

                <thead>

                    <tr>

                        <th>Designation</th>

                        <th>Function</th>

                        <th>Date</th>

                        <th>Time</th>

                        <th>Mode</th>

                        <th>Type</th>

                        <th>Interviewer</th>

                        <th>Status</th>

                        <th>CAS</th>

                        <th>Action</th>

                    </tr>

                </thead>

                <tbody>

                    <tr>

                        <td colspan="10" class="empty-row">

                            No Records Found

                        </td>

                    </tr>

                </tbody>

            </table>

        </div>
    `;

	frm.fields_dict.interview_panel.$wrapper.html(html);
	load_interviews(frm);
}

function load_interviews(frm) {
	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.get_interviews",

		args: {
			candidate: frm.doc.name,
		},

		callback: function (r) {
			let rows = "";

			if (r.message && r.message.length) {
				r.message.forEach(function (i) {
					rows += `

					<tr>

						<td>${i.designation || ""}</td>

						<td>${i.function || ""}</td>

						<td>${i.date || ""}</td>

						<td>

							${i.from_time || "00"}:${i.from_min || "00"}

							-

							${i.to_time || "00"}:${i.to_min || "00"}

						</td>

						<td>${i.mode || ""}</td>

						<td>${i.interview_type || ""}</td>

						<td>${i.interviewer || ""}</td>

						<td>${i.status || ""}</td>

						<td>-</td>

						<td>

							<a href="/app/interview-panel/${i.name}">
								<i class="fa fa-pencil"></i>
							</a>

							&nbsp;&nbsp;

							<a href="#" class="remove-interview" data-name="${i.name}" title="Remove">
    <i class="fa fa-calendar-times-o"></i>
</a>

						</td>

					</tr>

					`;
				});
			} else {
				rows = `

				<tr>

					<td colspan="10" class="empty-row">

						No Records Found

					</td>

				</tr>

				`;
			}

			frm.fields_dict.interview_panel.$wrapper.find("tbody").html(rows);
		},
	});
}
$(document).on("click", "#add_interview", function () {
	sessionStorage.setItem("candidate_application", cur_frm.doc.name);

	frappe.new_doc("Interview Panel");
});
$(document).on("click", ".remove-interview", function (e) {
	e.preventDefault();

	let interview_name = $(this).data("name");

	frappe.confirm("Are you sure you want to remove this interview?", function () {
		frappe.call({
			method: "frappe.client.delete",
			args: {
				doctype: "Interview Panel",
				name: interview_name,
			},
			callback: function () {
				frappe.show_alert({
					message: "Interview removed successfully",
					indicator: "green",
				});

				load_interviews(cur_frm);
			},
		});
	});
});
function render_resume(frm) {
	const uploaded = frm.doc.resume;
	const file_name = uploaded ? uploaded.split("/").pop() : "";

	const html = `
		<div class="custom-resume-ui">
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
					accept=".pdf, .doc, .docx"
					style= "display:none;"
				/>
			</div>
		</div>
	`;

	const wrapper = frm.fields_dict.resume.$wrapper;
	const input_wrapper = wrapper.find(".control-input-wrapper");

	// Hide default attach UI
	// Hide complete default attach control
	wrapper.find(".control-input-wrapper > *").hide();
	input_wrapper.children().hide();

	// Remove old custom UI
	wrapper.find(".custom-resume-ui").remove();

	// Append custom UI
	input_wrapper.append(html);

	// Button click
	input_wrapper
		.find(".btn-upload")
		.off("click")
		.on("click", function () {
			if (uploaded) {
				remove_file(frm, "resume", () => {
					render_resume(frm);
				});
			} else {
				const file_input = input_wrapper.find(".resume-file-input");
				file_input.trigger("click");

				file_input.off("change").on("change", function (e) {
					const file = e.target.files[0];

					if (!file) return;

					upload_file(frm, file, "resume", () => {
						render_resume(frm);
					});

					// same file dobara select krne ke liye

					$(this).val("");
				});
			}
		});
}

function call_send_assignment(frm) {
	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.send_assignment",

		args: {
			docname: frm.doc.name,

			assignment_link: frm.doc.assignment_link || "",
			assignment_attachment: frm.doc.assignment_attachment || "",
			email_template: frm.doc.email_template || "",
			assignment_mail: frm.doc.assignment_mail || "",
			email_manually_edited: frm.doc.email_manually_edited ? 1 : 0,
		},

		freeze: true,
		freeze_message: __("Sending Assignment..."),

		callback: function (r) {
			if (r.exc) return;

			frm.reload_doc().then(() => {
				if (frm.doc.email_manually_edited) {
					update_assignment_button(frm);
				} else {
					render_assignment_email(frm);
				}

				frappe.show_alert({
					message: r.message,
					indicator: "green",
				});
			});
		},
	});
}
function send_assignment(frm) {
	const is_resend = frm.doc.assignment_status === "Sent";

	frappe.confirm(
		is_resend
			? "Do you want to resend the assignment?"
			: "Do you want to send the assignment?",
		function () {
			call_send_assignment(frm);
		},
	);
}

// function render_assignment_action(frm) {
// 	if (!frm.doc.assignment_link && !frm.doc.assignment_attachment) {
// 		frm.fields_dict.assignment_action.$wrapper.empty();
// 		return;
// 	}

// 	frm.fields_dict.assignment_action.$wrapper.html(`
//         <div style="display:flex; justify-content: flex-start;">
//             <button class="btn btn-primary btn-send-assignment">
//                 ${
// 					["Sent", "Completed"].includes(frm.doc.assignment_status)
// 						? "Resend Assignment"
// 						: "Send Assignment"
// 				}
//             </button>
//         </div>
//     `);

// 	frm.fields_dict.assignment_action.$wrapper
// 		.find(".btn-send-assignment")
// 		.off("click")
// 		.on("click", function () {
// 			console.log("send button clicked");
// 			send_assignment(frm);
// 		});
// }
function render_assignment_action(frm) {
	if (!frm.doc.assignment_link && !frm.doc.assignment_attachment) {
		render_action_button(frm, {
			fieldname: "assignment_action",
		});
		return;
	}

	render_action_button(frm, {
		fieldname: "assignment_action",

		buttons: [
			{
				label: ["Sent", "Completed"].includes(frm.doc.assignment_status)
					? "Resend Assignment"
					: "Send Assignment",

				class: "btn-primary",

				on_click() {
					send_assignment(frm);
				},
			},
		],
	});
}
function update_assignment_button(frm) {
	let assignment_submit_url = "";

	if (frm.doc.assignment_token) {
		assignment_submit_url =
			window.location.origin + "/submit-assignment/new?token=" + frm.doc.assignment_token;
	}

	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.get_assignment_button",

		args: {
			assignment_submit_url: assignment_submit_url,
		},

		callback: function (r) {
			if (!r.message) return;

			let html = frm.doc.assignment_mail || "";

			html = html.replace(
				/<!-- ASSIGNMENT_BUTTON_START -->[\s\S]*?<!-- ASSIGNMENT_BUTTON_END -->/,
				r.message,
			);

			frm.set_value("assignment_mail", html);
		},
	});
}
function toggle_submitted_assignment(frm) {
	const show = !!frm.doc.submitted_assignment;

	frm.set_df_property("submitted_assignment", "hidden", !show);

	frm.set_df_property("submitted_assignment_html", "hidden", !show);
}
function render_submitted_assignment(frm) {
	if (!frm.doc.submitted_assignment) {
		frm.set_df_property("submitted_assignment", "hidden", 1);

		return;
	}

	frm.set_df_property("submitted_assignment", "hidden", 0);
	const uploaded = frm.doc.submitted_assignment;
	const file_name = uploaded ? uploaded.split("/").pop() : "";

	const html = `
		<div class="custom-upload-ui">

			<div class="assignment-upload-box">

				<div class="upload-status ${uploaded ? "uploaded" : "not-uploaded"}">

					${
						uploaded
							? `<a href="${uploaded}" target="_blank" class="resume-link">${file_name}</a>`
							: "Not Submitted"
					}

				</div>

				${
					uploaded
						? `
						<a
							href="${uploaded}"
							target="_blank"
							class="btn-upload"
						>
							View
						</a>
						`
						: ""
				}


			</div>

		</div>
	`;

	const wrapper = frm.fields_dict.submitted_assignment.$wrapper;
	const input_wrapper = wrapper.find(".control-input-wrapper");

	// Hide original Attach UI
	input_wrapper.find(".control-input").hide();

	// Remove old UI
	input_wrapper.find(".custom-upload-ui").remove();

	// Append custom UI
	input_wrapper.append(html);
}

function update_selected_documents(frm) {
	let selected_documents = [];

	$(".document-checkbox:checked").each(function () {
		const document_name = $(this).data("document");
		const row = $(this).closest(".document-row");
		const mandatory = row.find(".mandatory-checkbox");

		selected_documents.push({
			document: document_name,
			mandatory: mandatory.is(":checked") ? 1 : 0,
		});
	});
	console.log(selected_documents);
	frm.set_value("selected_documents", JSON.stringify(selected_documents)).then(() => {
		render_document_email(frm);
	});
}

function render_document(frm) {
	frappe.db
		.get_list("Document Master", {
			fields: ["name", "document_name"],
		})
		.then((docs) => {
			let html = `
				<div class="document-selection-card">

					<div class="document-selection-header">
						<h4>Documents</h4>
						<h4>Mandatory</h4>
					</div>

					<div class="document-selection-body">

			`;

			docs.forEach((doc) => {
				html += `
					<div class="document-row">

						<div class="document-left">
							<label class="document-label">

								<input
									type="checkbox"
									class="document-checkbox"
									data-document="${doc.document_name}"
								>

								<span>${doc.document_name}</span>

							</label>
						</div>

						<div class="document-right">

							<label class="mandatory-label">

								<input
									type="checkbox"
									class="mandatory-checkbox"
									disabled
								>

							</label>

						</div>

					</div>
				`;
			});

			// Button text decide karo
			const button_text =
				!frm.doc.document_status || frm.doc.document_status == "Not Sent"
					? "Send Required Documents"
					: "Resend Required Documents";

			html += `
					</div>

					<div class="document-selection-footer">

						<button
							type="button"
							class="btn btn-primary btn-send-documents">

							${button_text}

						</button>

					</div>

				</div>
			`;

			// Inject HTML
			frm.fields_dict.documents.$wrapper.html(html);

			// Restore saved documents
			const saved_documents = JSON.parse(frm.doc.selected_documents || "[]");

			const submitted_documents = JSON.parse(frm.doc.submitted_documents || "[]");
			const submitted_map = {};
			submitted_documents.forEach((d) => {
				if (d.file_url) {
					submitted_map[d.document] = true;
				}
			});

			saved_documents.forEach((doc) => {
				const checkbox = $(`.document-checkbox[data-document="${doc.document}"]`);

				if (!checkbox.length) return;

				const row = checkbox.closest(".document-row");

				const mandatory = row.find(".mandatory-checkbox");

				// Restore values
				checkbox.prop("checked", true);

				if (doc.mandatory) {
					mandatory.prop("checked", true);
				}

				// Read Only after Send
				checkbox.prop("disabled", true);
				mandatory.prop("disabled", true);

				// Show Submitted badge only if uploaded
				if (submitted_map[doc.document]) {
					if (!row.find(".submitted-badge").length) {
						row.find(".document-left").append(`
				<span class="badge badge-success submitted-badge ml-2">
					Submitted
				</span>
			`);
					}
				}
			});

			// Button event
			$(".btn-send-documents")
				.off("click")
				.on("click", function () {
					send_required_documents(frm);
				});

			// Remove old events
			$(".document-checkbox, .mandatory-checkbox").off("change");

			// Document checkbox
			$(".document-checkbox").on("change", function () {
				const is_selected = $(this).is(":checked");

				const row = $(this).closest(".document-row");

				const mandatory = row.find(".mandatory-checkbox");

				if (is_selected) {
					mandatory.prop("disabled", false);
				} else {
					mandatory.prop("checked", false);
					mandatory.prop("disabled", true);
				}

				update_selected_documents(frm);
				toggle_resend_button(frm);
			});

			// Mandatory checkbox
			$(".mandatory-checkbox").on("change", function () {
				update_selected_documents(frm);
			});
			toggle_resend_button(frm);
		});
}

function toggle_resend_button(frm) {
	// First Time Send
	if (!frm.doc.document_status || frm.doc.document_status === "Not Sent") {
		$(".btn-send-documents").prop("disabled", false);
		return;
	}

	const submitted_documents = JSON.parse(frm.doc.submitted_documents || "[]");

	// Uploaded Documents ka Set

	const submitted_set = new Set(
		submitted_documents.filter((d) => d.file_url).map((d) => d.document.trim().toLowerCase()),
	);
	let has_new_document = false;

	$(".document-checkbox:checked").each(function () {
		const document_name = $(this).data("document").trim().toLowerCase();

		if (!submitted_set.has(document_name)) {
			has_new_document = true;
			return false; // break loop
		}
	});
	$(".btn-send-documents").prop("disabled", !has_new_document);
}

function send_required_documents(frm) {
	if (frm.is_dirty()) {
		frm.save().then(() => {
			call_send_required_documents(frm);
		});
	} else {
		call_send_required_documents(frm);
	}
}
function render_document_email(frm) {
	// Email Template select nahi hai to kuch mat karo
	if (!frm.doc.document_email_template) {
		return;
	}

	let document_submit_url = "";

	if (frm.doc.document_token) {
		document_submit_url =
			window.location.origin + "/submit-documents/new?token=" + frm.doc.document_token;
	}

	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.get_document_email_template",

		args: {
			template: frm.doc.document_email_template,
			doc: frm.doc,
			document_submit_url: document_submit_url,
		},

		callback: function (r) {
			if (!r.message) {
				return;
			}

			is_document_auto_rendering = true;

			frm.set_value("document_mail", r.message).then(() => {
				is_document_auto_rendering = false;
				update_document_button(frm);
			});
		},
	});
}
function call_send_required_documents(frm) {
	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.send_required_documents",

		args: {
			docname: frm.doc.name,
		},

		callback: function (r) {
			if (!r.exc) {
				frappe.show_alert({
					message: r.message,
					indicator: "green",
				});

				frm.reload_doc().then(() => {
					if (frm.doc.document_email_manually_edited) {
						update_document_button(frm);
					} else {
						render_document_email(frm);
					}
				});
			}
		},
	});
}
function render_submitted_documents(frm) {
	let wrapper = frm.fields_dict.submitted_documents_html.$wrapper;

	wrapper.empty();

	let documents = [];

	try {
		documents = JSON.parse(frm.doc.submitted_documents || "[]");
	} catch (e) {
		console.error(e);
		documents = [];
	}

	// Sirf uploaded documents show karo
	documents = documents.filter((doc) => doc.file_url);

	if (!documents.length) {
		wrapper.html(`
			<div class="text-muted text-center p-4">
				No Submitted Documents
			</div>
		`);
		return;
	}

	let html = `
		<div class="submitted-document-container">
	`;

	documents.forEach((doc) => {
		html += `
			<div class="submitted-document-card">

				<div>

					<div class="submitted-document-title">

						${doc.document}

						${doc.mandatory ? `<span class="text-danger">*</span>` : ""}

					</div>
				</div>

				<div class="submitted-document-buttons">

					<a
						href="${doc.file_url}"
						target="_blank"
						class="btn btn-success btn-sm">

						View

					</a>

					<button
						type="button"
						class="btn btn-dark btn-sm remove-document"
						data-document="${doc.document}">

						Remove

					</button>

				</div>

			</div>
		`;
	});

	html += `</div>`;

	wrapper.html(html);

	// Remove Event
	wrapper
		.find(".remove-document")
		.off("click")
		.on("click", function () {
			remove_submitted_document(frm, $(this).data("document"));
		});
}
$(document)
	.off("click", ".remove-document")
	.on("click", ".remove-document", function () {
		const document_name = $(this).data("document");

		frappe.confirm(
			`Are you sure you want to remove <b>${document_name}</b>?`,

			function () {
				// YES
				frappe.call({
					method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.remove_submitted_document",

					args: {
						candidate: cur_frm.doc.name,
						document_name: document_name,
					},

					callback: function () {
						cur_frm.reload_doc();
					},
				});
			},

			function () {
				// NO
			},
		);
	});

function update_document_button(frm) {
	let document_submit_url = "";

	if (frm.doc.document_token) {
		document_submit_url =
			window.location.origin + "/submit-documents/new?token=" + frm.doc.document_token;
	}

	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.get_document_button",

		args: {
			document_submit_url: document_submit_url,
		},

		callback: function (r) {
			if (!r.message) return;

			let html = frm.doc.document_mail || "";

			html = html.replace(
				/<!-- DOCUMENT_BUTTON_START -->[\s\S]*?<!-- DOCUMENT_BUTTON_END -->/,
				r.message,
			);

			frm.set_value("document_mail", html);
		},
	});
}

// ----------------- Offer Email -------------------- //

function fetch_candidate(frm) {
	console.log("Called");
	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.get_required_documents",
		args: {
			candidate_id: frm.doc.candidate_id,
		},
		callback: function (r) {
			if (!r.message || !r.message.valid) {
				frappe.msgprint("Invalid Link");
				return;
			}
			frm.set_value("offer_candidate_id", r.message.candidate_id);
			frm.set_value("offer_candidate_name", r.message.candidate_name);
			frm.set_value("offer_designation", r.message.designation);
		},
	});
}

function render_offer_email_template(frm, template_field = "offer_email_template") {
	console.log("Rendering:", template_field, "=>", frm.doc[template_field]);
	if (!frm.doc[template_field]) {
		frm.set_value("offer_mail", "");
		return;
	}

	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.get_offer_letter_email_template",

		args: {
			template: frm.doc[template_field],
			data: {
				name: frm.doc.name,
				first_name_as_per_aadhar: frm.doc.first_name_as_per_aadhar,
				last_name_as_per_aadhar: frm.doc.last_name_as_per_aadhar,
				designation: frm.doc.designation,
				joining_date: frm.doc.joining_date,
				annual_salary: frm.doc.annual_salary,
				probation_period: frm.doc.probation_period,
				office_location: frm.doc.office_location,
			},
		},

		callback(r) {
			console.log("Response received for:", template_field);
			if (!r.message?.success) {
				return;
			}

			frm.set_value("offer_mail", r.message.message);
		},
	});
}
function render_send_button(frm) {
	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.get_offer_button_state",
		args: {
			candidate: frm.doc.name,
		},
		callback(r) {
			build_offer_buttons(frm, r.message);
		},
	});
}
function send_offer_mail(frm) {
	if (!frm.doc.offer_email_template) {
		frappe.msgprint("Please select Offer Email Template.");
		return;
	}

	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.send_offer_mail",

		args: {
			docname: frm.doc.name,
		},

		freeze: true,
		freeze_message: __("Sending Offer Mail..."),

		callback(r) {
			if (r.exc) return;

			frappe.show_alert({
				message: r.message.message,
				indicator: "green",
			});
			frm.reload_doc().then(() => {
				render_current_offer_template(frm);
				render_send_button(frm);
			});
		},

		error(err) {
			console.error(err);
			frappe.msgprint(__("Failed to send Offer Mail."));
		},
	});
}

function resend_offer_mail(frm) {
	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.resend_offer_mail",

		args: {
			docname: frm.doc.name,
		},

		freeze: true,
		freeze_message: __("Sending Revised Offer Mail..."),

		callback(r) {
			if (r.exc) {
				return;
			}
			frm.reload_doc().then(() => {
				render_current_offer_template(frm);
				render_send_button(frm);
			});

			frappe.show_alert({
				message: r.message.message,
				indicator: "green",
			});
		},

		error(err) {
			console.error(err);

			frappe.msgprint(__("Failed to resend Offer Mail."));
		},
	});
}

function build_offer_buttons(frm, state) {
	render_action_button(frm, {
		fieldname: "send_button",

		buttons: [
			{
				label: "Save & Send Offer Mail",

				class: "btn-dark",

				disabled: !state.send,

				on_click() {
					frappe.confirm("Do you want to send the offer mail?", function () {
						if (frm.is_dirty()) {
							frm.save().then(() => {
								send_offer_mail(frm);
							});
						} else {
							send_offer_mail(frm);
						}
					});
				},
			},

			{
				label: "Resend Offer Mail",

				class: "btn-secondary",

				disabled: !state.resend,

				on_click() {
					frappe.confirm("Do you want to resend the revised offer mail?", function () {
						if (frm.is_dirty()) {
							frm.save().then(() => {
								resend_offer_mail(frm);
							});
						} else {
							resend_offer_mail(frm);
						}
					});
				},
			},
		],
	});
}
function load_offer_snapshot(frm) {
	if (!frm.doc.name) return;

	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.get_offer_snapshot",

		args: {
			candidate: frm.doc.name,
		},

		callback(r) {
			offer_snapshot = r.message || {};

			render_current_offer_template(frm);
		},
	});
}

function normalize(value) {
	return String(value || "").trim();
}

function is_offer_revised(frm) {
	if (!offer_snapshot) {
		return false;
	}

	const current = {
		designation: normalize(frm.doc.designation),
		joining_date: normalize(frm.doc.joining_date),
		annual_salary: normalize(frm.doc.annual_salary),
		probation_period: normalize(frm.doc.probation_period),
		office_location: normalize(frm.doc.office_location),
	};

	const snapshot = {
		designation: normalize(offer_snapshot.designation),
		joining_date: normalize(offer_snapshot.joining_date),
		annual_salary: normalize(offer_snapshot.annual_salary),
		probation_period: normalize(offer_snapshot.probation_period),
		office_location: normalize(offer_snapshot.location),
	};

	console.log("Current :", current);
	console.log("Snapshot:", snapshot);

	return JSON.stringify(current) !== JSON.stringify(snapshot);
}
function render_current_offer_template(frm) {
	// Unsaved changes → Revised template
	if (frm.doc.offer_status === "Rejected" && is_offer_revised(frm)) {
		render_offer_email_template(frm, "revised_offer_email_template");
		return;
	}

	// Saved template → Use whatever was last sent
	if (frm.doc.last_offer_template) {
		render_offer_email_template(frm, frm.doc.last_offer_template);
		return;
	}

	// Default
	render_offer_email_template(frm, "offer_email_template");
}

// ----------------------------- Agreement Section --------------------------- //
function render_agreement(frm) {
	const uploaded = frm.doc.upload_agreement;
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
				/>

			</div>
		</div>
	`;

	const wrapper = frm.fields_dict.upload_agreement.$wrapper;
	const input_wrapper = wrapper.find(".control-input-wrapper");

	// Remove old custom UI
	input_wrapper.find(".custom-upload-ui").remove();

	// Hide default attach UI
	input_wrapper.find("textarea").hide();

	// Add custom UI
	input_wrapper.append(html);

	// Upload / Remove
	input_wrapper
		.find(".btn-upload")
		.off("click")
		.on("click", function () {
			if (uploaded) {
				remove_file(frm, "upload_agreement", () => {
					render_agreement(frm);
					render_agreement_send_button(frm);
				});

				return;
			}

			input_wrapper.find(".resume-file-input").trigger("click");
		});

	// File Select
	input_wrapper
		.find(".resume-file-input")
		.off("change")
		.on("change", function (e) {
			const file = e.target.files[0];

			if (!file) return;

			upload_file(frm, file, "upload_agreement", () => {
				render_agreement(frm);
				render_agreement_send_button(frm);
			});

			$(this).val("");
		});
}

function render_agreement_send_button(frm) {
	const wrapper = frm.fields_dict.send.$wrapper;
	const input_wrapper = wrapper.find(".control-input-wrapper");

	// Remove old custom UI
	input_wrapper.find(".custom-send-ui").remove();

	// Hide default text input

	input_wrapper.children().hide();

	if (!frm.doc.upload_agreement) {
		return;
	}

	const html = `
		<div class="custom-send-ui">
			<button
				type="button"
				class="btn btn-primary btn-send-agreement"
			>
				${["Sent", "Submitted"].includes(frm.doc.agreement_status) 
					? "Resend Agreement" 
					: "Send Agreement"
				}
			</button>
		</div>
	`;

	input_wrapper.append(html);

	input_wrapper
		.find(".btn-send-agreement")
		.off("click")
		.on("click", function () {
			send_agreement(frm);
		});
}

function upload_file(frm, file, fieldname, callback = null) {
	if (!validate_file(file)) return;

	let form_data = new FormData();

	form_data.append("file", file);

	form_data.append("docname", frm.doc.name);

	form_data.append("fieldname", fieldname);

	$.ajax({
		url: "/api/method/candidate_onboarding.api.upload_candidate_file",

		type: "POST",

		data: form_data,

		processData: false,

		contentType: false,

		headers: {
			"X-Frappe-CSRF-Token": frappe.csrf_token,
		},

		success(r) {
			if (!r.message) return;

			frm.set_value(fieldname, r.message.file_url).then(() => {
				if (callback) {
					callback();
				}

				frappe.show_alert({
					message: "File uploaded successfully",
					indicator: "green",
				});
			});
		},

		error(xhr) {
			console.log(xhr);

			console.log(xhr.responseText);

			console.log(xhr.responseJSON);

			frappe.msgprint(xhr.responseText || __("File upload failed."));
		},
	});
}

function remove_file(frm, fieldname, callback = null) {
	frappe.call({
		method: "candidate_onboarding.api.remove_candidate_file",

		args: {
			docname: frm.doc.name,

			fieldname: fieldname,
		},

		callback() {
			frm.set_value(fieldname, "").then(() => {
				if (callback) {
					callback();
				}

				const wrapper = frm.fields_dict[fieldname].$wrapper;

				wrapper.find(".attached-file").hide();
				wrapper.find(".btn-attach").hide();
				wrapper.find(".attach-btn").hide();
				wrapper.find(".control-value").hide();

				frappe.show_alert({
					message: "File removed successfully",
					indicator: "orange",
				});
			});
		},
	});
}
function validate_file(file) {
	const allowed_extensions = ["pdf", "doc", "docx"];

	const extension = file.name.split(".").pop().toLowerCase();

	if (!allowed_extensions.includes(extension)) {
		frappe.msgprint(__("Only PDF, DOC and DOCX files are allowed."));

		return false;
	}

	if (file.size > 10 * 1024 * 1024) {
		frappe.msgprint(__("Maximum file size is 10 MB."));

		return false;
	}

	return true;
}
function render_action_button(frm, options) {
	const { fieldname, buttons = [] } = options;

	const wrapper = frm.fields_dict[fieldname].$wrapper;

	if (!buttons.length) {
		wrapper.empty();
		return;
	}

	let html = `<div class="custom-action-buttons">`;

	buttons.forEach((button, index) => {
		html += `
			<button
				type="button"
				class="btn ${button.class || "btn-primary"} btn-action-${index}"
				${button.disabled ? "disabled" : ""}
			>
				${button.label}
			</button>
		`;
	});

	html += `</div>`;

	wrapper.html(html);

	buttons.forEach((button, index) => {
		wrapper.find(`.btn-action-${index}`).off("click").on("click", button.on_click);
	});
}
function render_agreement_email(frm) {
	if (!frm.doc.agreement_email_template) {
		frm.set_value("agreement_mail", "");
		return;
	}
	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.get_agreement_email_template",

		args: {
			template: frm.doc.agreement_email_template,
			doc: frm.doc,
		},

		callback: function (r) {
			if (!r.message) {
				return;
			}

			is_agreement_auto_rendering = true;

			frm.set_value("agreement_mail", r.message.mail).then(() => {
				is_agreement_auto_rendering = false;
			});
		},
	});
}

function send_agreement(frm) {
	const is_resend = frm.doc.agreement_status === "Sent";

	frappe.confirm(
		is_resend ? "Do you want to resend the agreement?" : "Do you want to send the agreement?",
		function () {
			call_send_agreement(frm);
		},
	);
}

function call_send_agreement(frm) {
	frappe.call({
		method: "candidate_onboarding.candidate_onboarding.doctype.candidate_application.candidate_application.send_agreement",

		args: {
			docname: frm.doc.name,

			upload_agreement: frm.doc.upload_agreement || "",
			agreement_email_template: frm.doc.agreement_email_template || "",
			agreement_mail: frm.doc.agreement_mail || "",
			agreement_email_manually_edited: frm.doc.agreement_email_manually_edited ? 1 : 0,
		},

		freeze: true,
		freeze_message: __("Sending Agreement..."),

		callback: function (r) {
			if (r.exc || !r.message) {
				return;
			}

			frappe.show_alert({
				message: r.message,
				indicator: "green",
			});

			frm.reload_doc();
		},
	});
}
