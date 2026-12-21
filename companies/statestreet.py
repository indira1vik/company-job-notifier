from companies.platforms.workday import workday_company

COMPANY = workday_company(
    slug="statestreet",
    display_name="State Street",
    host="statestreet.wd1.myworkdayjobs.com",
    tenant="statestreet",
    site="Global",
    applied_facets={
        # Country: United States of America
        "Location_Country": ["bc33aa3152ec42d4995f4791a106ed09"],
        # Job family group: Technology
        "jobFamilyGroup": ["56250981e7cb01b9a0c0c6893041490c"],
    },
)
