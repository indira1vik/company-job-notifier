"""Workday (the company itself): every job in the United States."""

from companies.platforms.workday import workday_company

COMPANY = workday_company(
    slug="workday",
    display_name="Workday",
    host="workday.wd5.myworkdayjobs.com",
    tenant="workday",
    site="Workday",
    applied_facets={
        # Country: United States of America
        "Location_Country": ["bc33aa3152ec42d4995f4791a106ed09"],
    },
)
