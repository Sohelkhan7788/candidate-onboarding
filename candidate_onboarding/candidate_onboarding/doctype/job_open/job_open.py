# Copyright (c) 2026, sohel khan and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class JobOpen(Document):
	def before_insert(self):
		if not self.job_id:
			count = frappe.db.count("Job Open") + 1
			self.job_id = f"JOB{count:04d}/2627"