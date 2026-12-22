from companies.platforms.workday import workday_company

COMPANY = workday_company(
    slug="visa",
    display_name="Visa",
    host="visa.wd5.myworkdayjobs.com",
    tenant="visa",
    site="Visa",
    applied_facets={
        # Country: United States of America
        "locationCountry": ["bc33aa3152ec42d4995f4791a106ed09"],
        "jobFamilyGroup": [
            "e8c806498390105c6260a580252a0363",  # Engineering & Technology
            "d48eccdc23121000b8a44df0bd370000",  # Data Science & Analytics
        ],
    },
)
