from companies.platforms.eightfold import eightfold_company

COMPANY = eightfold_company(
    slug="netflix",
    display_name="Netflix",
    host="explore.jobs.netflix.net",
    domain="netflix.com",
    # Region: US and Canada
    filters={"Region": "ucan"},
    search_url="https://explore.jobs.netflix.net/careers?pid=790320175578&Region=ucan&domain=netflix.com&sort_by=new",
)
