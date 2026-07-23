frappe.ui.form.on("Interview Panel", {
	refresh(frm) {
		const picker = frm.fields_dict.date.datepicker;

		if (picker && typeof picker.update === "function") {
			picker.update({
				minDate: new Date(),
			});
		}

		// Default Email Template
		if (!frm.doc.email_template) {
			frm.set_value("email_template", "Technical Round Mail");
		}

		// New Interview Panel + Browser Refresh (F5) support
		if (frm.is_new() && !frm.doc.candidate) {
			const candidate = sessionStorage.getItem("candidate_application");

			if (candidate) {
				frm.set_value("candidate", candidate);
			}
		}

		// Candidate details fetch
		if (frm.doc.candidate) {
			fetch_candidate_details(frm);
		}

		toggle_interview_location(frm);

		update_time_options(frm);

		frm.trigger("email_template");
	},

	after_save(frm) {
	if (frm.doc.candidate) {
		sessionStorage.removeItem("candidate_application");

		frappe.set_route("Form", "Candidate Application", frm.doc.candidate);
	}
	},

	candidate(frm) {
		fetch_candidate_details(frm);
	},

	mode(frm) {
		toggle_interview_location(frm);
		frm.trigger("email_template");
	},

	date(frm) {
		update_time_options(frm);
		frm.trigger("email_template");
	},
	from_time(frm) {
		update_time_options(frm);
		frm.trigger("email_template");
	},
	to_time(frm) {
		update_time_options(frm);
		frm.trigger("email_template");
	},

	interviewer(frm) {
		frm.trigger("email_template");
	},
	interview_type(frm) {
		frm.trigger("email_template");
	},
	interview_location(frm) {
		frm.trigger("email_template");
	},
	email_template(frm) {
		if (!frm.doc.email_template) {
			frm.set_value("email_content", "");
			return;
		}

		frappe.call({
			method: "candidate_onboarding.candidate_onboarding.doctype.interview_panel.interview_panel.get_email_template",

			args: {
				template: frm.doc.email_template,
				doc: frm.doc,
			},

			callback(r) {
				if (r.message) {
					frm.set_value("email_content", r.message);
				}
			},
		});
	},
});

function toggle_interview_location(frm) {
	if (frm.doc.mode === "Online") {
		frm.set_df_property("interview_location", "hidden", 1);
	} else {
		frm.set_df_property("interview_location", "hidden", 0);
	}
}

function fetch_candidate_details(frm) {
	if (!frm.doc.candidate) return;

	frappe.db.get_doc("Candidate Application", frm.doc.candidate).then((doc) => {
		frm.set_value("candidate_id", doc.candidate_id);

		frm.set_value(
			"candidate_name",
			`${doc.first_name_as_per_aadhar || ""} ${doc.middle_name_as_per_aadhar || ""} ${doc.last_name_as_per_aadhar || ""}`
				.replace(/\s+/g, " ")
				.trim(),
		);

		frm.set_value("designation", doc.designation);
		frm.set_value("function", doc.function);
		frm.set_value("location", doc.location);
		frm.set_value("education", doc.education);
		frm.trigger("email_template");
	});
}
function update_time_options(frm) {
	if (!frm.doc.date) return;

	const today = frappe.datetime.get_today();

	// Hours 01-12
	const allHours = Array.from({ length: 12 }, (_, i) => String(i + 1).padStart(2, "0"));

	// Minutes 00-59
	const allMinutes = Array.from({ length: 60 }, (_, i) => String(i).padStart(2, "0"));

	// Future Date
	if (frm.doc.date !== today) {
		frm.set_df_property("from_time", "options", allHours.join("\n"));
		frm.set_df_property("from_min", "options", allMinutes.join("\n"));

		frm.refresh_field("from_time");
		frm.refresh_field("from_min");
		return;
	}

	// Today's Date
	const now = new Date();

	let currentHour = now.getHours();
	const currentMinute = now.getMinutes();

	// Convert 24 -> 12 hour
	currentHour = currentHour % 12;
	currentHour = currentHour === 0 ? 12 : currentHour;

	// Hours
	let hours = [];
	for (let i = currentHour; i <= 12; i++) {
		hours.push(String(i).padStart(2, "0"));
	}

	frm.set_df_property("from_time", "options", hours.join("\n"));
	frm.refresh_field("from_time");

	// Minutes
	let minutes = [];

	if (parseInt(frm.doc.from_time || currentHour) === currentHour) {
		let startMinute = currentMinute + 5;

		if (startMinute >= 60) {
			startMinute = 0;
		}

		for (let i = startMinute; i < 60; i++) {
			minutes.push(String(i).padStart(2, "0"));
		}
	} else {
		minutes = allMinutes;
	}

	frm.set_df_property("from_min", "options", minutes.join("\n"));
	frm.refresh_field("from_min");
}