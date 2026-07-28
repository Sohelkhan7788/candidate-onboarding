app_name = "candidate_onboarding"
app_title = "Candidate Onboarding"
app_publisher = "sohel khan"
app_description = "candidate onboarding"
app_email = "soyalkhan1402@gmail.com"
app_license = "mit"

webform_include_js = {
    "Job Application": "public/js/job_application.js"
    
}
web_include_css = "/assets/candidate_onboarding/css/job_application.css"

app_include_css = "/assets/candidate_onboarding/css/candidate_application.css"

fixtures = [
    {
        "dt": "Custom Field",
        "filters": [
            ["dt", "=", "Location"]
        ]
    },
    {
        "dt": "Property Setter",
        "filters": [
            ["doc_type", "=", "Location"]
        ]
    }
]