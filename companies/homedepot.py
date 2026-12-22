"""Home Depot: corporate Technology jobs in the US, from the job feed behind careers.homedepot.com."""

from urllib.parse import urlencode

from companies.platforms import json_api
from companies.base import CompanyDefinition
from core.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
)

API_URL = "https://jobsapi-google.m-cloud.io/api/job/search"
COMPANY_ID = "companies/8454851f-07b7-4e4c-9b5f-00e0ffbfcb09"
SEARCH_URL = (
    "https://careers.homedepot.com/job-search-results/?location=United%20States&country=US&radius=10"
    "&parent_category=Corporate&category[]=Technology"
)
FILTERS = 'parent_category="Corporate" AND primary_category="Technology" AND country="US"'
PAGE_SIZE = 100


def parse_results(data: dict) -> list[dict]:
    jobs = []
    for result in data.get("searchResults") or []:
        job = result["job"]
        location = ", ".join(part for part in (job.get("primary_city"), job.get("primary_state")) if part)
        jobs.append(
            {
                "key": str(job["id"]),
                "job_id": job.get("ref") or str(job["id"]),
                "title": " ".join(job["title"].split()),
                "location": f"{location} (Remote)" if job.get("location_type") == "Remote" else location,
                "posted": str(job.get("open_date") or "")[:10],
                "url": job["url"],
            }
        )
    return jobs


async def fetch_page_html(page, runtime_config, url: str) -> str:
    page_num = json_api.page_num_from_url(url)
    print(f"[{runtime_config.slug}] Loading job feed page {page_num}")
    query = urlencode(
        {
            "pageSize": PAGE_SIZE,
            "offset": (page_num - 1) * PAGE_SIZE,
            "companyName": COMPANY_ID,
            "customAttributeFilter": FILTERS,
            "orderBy": "posting_publish_time desc",
        }
    )
    response = await json_api.request_with_retry(
        lambda: page.context.request.get(f"{API_URL}?{query}", timeout=30000)
    )
    if not response.ok:
        raise RuntimeError(f"Home Depot job feed failed with status {response.status}")
    data = await response.json()
    return json_api.make_payload(parse_results(data), data.get("totalHits"))


COMPANY = CompanyDefinition(
    slug="homedepot",
    display_name="Home Depot",
    default_search_url=SEARCH_URL,
    default_max_pages=20,
    default_full_scrape_max_pages=20,
    wait_selectors=(),
    build_search_url=json_api.build_search_url,
    parse_jobs=json_api.parse_jobs,
    get_total_pages=json_api.total_pages_getter(PAGE_SIZE),
    get_total_results=json_api.get_total_results,
    fetch_page_html=fetch_page_html,
    excluded_role_keywords=EXCLUDED_LEVEL_KEYWORDS,
    excluded_title_phrases=DEFAULT_EXCLUDED_TITLE_PHRASES,
    included_title_keywords=WANTED_TITLE_KEYWORDS,
)
