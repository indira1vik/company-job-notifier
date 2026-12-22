from companies.platforms.workday import is_us_posting, workday_company

COMPANY = workday_company(
    slug="invesco",
    display_name="Invesco",
    host="invesco.wd1.myworkdayjobs.com",
    tenant="invesco",
    site="IVZ",
    applied_facets={
        # Job family group: Technology (from the careers page link)
        "jobFamilyGroup": ["97a56ab3ad0b1018c668298bbb010001"],
    },
    # No country filter in the link; keep US postings.
    posting_filter=is_us_posting,
)
