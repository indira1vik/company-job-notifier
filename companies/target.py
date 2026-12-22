"""Target: corporate jobs in the United States, via the search behind corporate.target.com/careers."""

from companies.platforms import json_api
from companies.base import CompanyDefinition
from core.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
)

BASE_URL = "https://corporate.target.com"
API_URL = f"{BASE_URL}/api/jobsearch"
SEARCH_URL = f"{BASE_URL}/careers/job-search?currentPage=1&jobCategories=Corporate&country=United%20States"
PAGE_SIZE = 15  # fixed by the site


def parse_results(data: dict) -> list[dict]:
    jobs = []
    for result in data.get("results") or []:
        job = result.get("document") or {}
        job_id, title = str(job.get("requisitionid") or "").strip(), str(job.get("title") or "").strip()
        if not job_id or not title:
            continue
        jobs.append(
            {
                "key": job_id,
                "job_id": job_id,
                "title": title,
                "team": job.get("primarycategory") or "",
                "location": ", ".join(part for part in (job.get("city"), job.get("stateabbreviated")) if part),
                "posted": str(job.get("dateposted") or "")[:10],
                "url": f"{BASE_URL}{job.get('url') or '/careers/job-search'}",
            }
        )
    return jobs


async def fetch_page_html(page, runtime_config, url: str) -> str:
    page_num = json_api.page_num_from_url(url)
    print(f"[{runtime_config.slug}] Loading search page {page_num}")
    # "hierarchy" is what the site sends for the "Corporate" choice in its search link.
    form = {"currentPage": page_num, "q": "", "hierarchy": "Corporate", "country": "United States", "culture": "en-us"}
    response = await json_api.request_with_retry(
        lambda: page.context.request.post(API_URL, form=form, timeout=30000)
    )
    if not response.ok:
        raise RuntimeError(f"Target search request failed with status {response.status}")
    data = await response.json()
    return json_api.make_payload(parse_results(data), data.get("count"))


COMPANY = CompanyDefinition(
    slug="target",
    display_name="Target",
    default_search_url=SEARCH_URL,
    default_max_pages=100,
    default_full_scrape_max_pages=100,
    wait_selectors=(),
    build_search_url=json_api.build_search_url,
    parse_jobs=json_api.parse_jobs,
    get_total_pages=json_api.total_pages_getter(PAGE_SIZE),
    get_total_results=json_api.get_total_results,
    fetch_page_html=fetch_page_html,
    excluded_role_keywords=EXCLUDED_LEVEL_KEYWORDS,
    excluded_title_phrases=DEFAULT_EXCLUDED_TITLE_PHRASES,
    included_title_keywords=WANTED_TITLE_KEYWORDS,
    page_concurrency=4,
)
