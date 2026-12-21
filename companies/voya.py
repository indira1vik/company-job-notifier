from companies.platforms.workday import is_us_posting, workday_company

COMPANY = workday_company(
    slug="voya",
    display_name="Voya Financial",
    host="godirect.wd5.myworkdayjobs.com",
    tenant="godirect",
    site="voya_jobs",
    applied_facets={
        # Job family group from the careers page link
        "jobFamilyGroup": ["501d456ddb5410d2886ad131b5b65c27"],
    },
    # No country filter in the link; keep US postings.
    posting_filter=is_us_posting,
)
