"""CVS Health jobs from jobs.cvshealth.com (Phenom), read from the search data feed behind the page."""

from companies.platforms.phenom import phenom_company

COMPANY = phenom_company(
    slug="cvs",
    display_name="CVS Health",
    base_url="https://jobs.cvshealth.com",
    ref_num="CVSCHLUS",
    country="United States",
    # Jobs matching the keyword "software". Change the keyword here to search for something else.
    search_url="https://jobs.cvshealth.com/us/en/search-results?keywords=software",
    # jobs.cvshealth.com and the Workday site (cvs_wd) list the same requisitions.
    shares_jobs_with=("cvs_wd",),
)
