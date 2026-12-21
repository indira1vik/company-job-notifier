"""Accenture US "Early Career" jobs, from the job search feed behind accenture.com/us-en/careers.

The feed takes a form, the same one the search page sends: country USA and the Experience filter
(jobTypeDescription) set to "Early Career".
"""

import json

from companies.platforms import json_api
from companies.base import CompanyDefinition
from core.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
)

SEARCH_URL = "https://www.accenture.com/us-en/careers/jobsearch?jt=Early%20Career"
API_URL = "https://www.accenture.com/api/accenture/elastic/findjobs"
PAGE_SIZE = 100
# The Experience filter from SEARCH_URL (jt=Early Career).
JOB_FILTERS = [{"fieldName": "jobTypeDescription.keyword", "items": ["Early Career"], "multiSelect": False}]


def _form(start: int) -> dict:
    return {
        "startIndex": str(start),
        "maxResultSize": str(PAGE_SIZE),
        "jobKeyword": "",
        "jobCountry": "USA",
        "jobLanguage": "en",
        "countrySite": "us-en",
        "sortBy": "1",  # newest
        "searchType": "vectorSearch",
        "totalHits": "true",
        "jobFilters": json.dumps(JOB_FILTERS),
    }


async def fetch_page_html(page, runtime_config, url: str) -> str:
    page_num = json_api.page_num_from_url(url)
    print(f"[{runtime_config.slug}] Loading Accenture job feed page {page_num}")
    response = await json_api.request_with_retry(
        lambda: page.context.request.post(
            API_URL,
            multipart=_form((page_num - 1) * PAGE_SIZE),
            headers={"origin": "https://www.accenture.com", "referer": SEARCH_URL},
            timeout=30000,
        )
    )
    if not response.ok:
        raise RuntimeError(f"Accenture job feed request failed with status {response.status}")
    data = await response.json()

    jobs = []
    for job in data.get("data") or []:
        job_id = str(job.get("requisitionId") or "").strip()
        title = " ".join(str(job.get("title") or "").split())
        if not job_id or not title or job.get("country") not in (None, "USA"):
            continue
        detail = str(job.get("jobDetailUrl") or "").replace("{0}", "us-en")
        jobs.append(
            {
                "key": job_id,
                "job_id": job_id,
                "title": title,
                "team": ", ".join(job.get("jobFamilyGroup") or []),
                "location": json_api.format_locations(job.get("location") or []),
                "posted": str(job.get("updateDate") or "")[:10],
                "url": detail or SEARCH_URL,
            }
        )
    return json_api.make_payload(jobs, ((data.get("totalHits") or {}).get("total")))


COMPANY = CompanyDefinition(
    slug="accenture",
    display_name="Accenture",
    default_search_url=SEARCH_URL,
    default_max_pages=10,
    default_full_scrape_max_pages=10,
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
