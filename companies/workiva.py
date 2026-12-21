from companies.platforms.workday import is_us_posting, workday_company

COMPANY = workday_company(
    slug="workiva",
    display_name="Workiva",
    host="workiva.wd503.myworkdayjobs.com",
    tenant="workiva",
    site="careers",
    applied_facets={},
    # No country filter on the site; paths look like "/job/USA---Remote/..." or "/job/Remote---MA/...".
    posting_filter=is_us_posting,
)
