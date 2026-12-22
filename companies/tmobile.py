"""T-Mobile: Technology and Information Technology jobs from careers.t-mobile.com, newest update first.

Each results page carries its 10 jobs as JSON in the page source. It has no posting dates.
"""

import json
from urllib.parse import urljoin

from companies.platforms import json_api
from companies.base import CompanyDefinition
from core.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
)

SITE_URL = "https://careers.t-mobile.com/"
FILTERS = (
    "?filter%5Bcategory%5D%5B0%5D=Technology&filter%5Bcategory%5D%5B1%5D=Information%20Technology&sort_by=update_date"
)
PAGE_SIZE = 10
STATE_MARKER = "__PRELOAD_STATE__ = "


def parse_page(html: str) -> tuple[list[dict], int | None]:
    start = html.find(STATE_MARKER)
    if start < 0:
        raise RuntimeError("T-Mobile page has no job data; the page has probably changed")
    search = json.JSONDecoder().raw_decode(html[start + len(STATE_MARKER):])[0]["jobSearch"]
    jobs = []
    for job in search.get("jobs") or []:
        us_locations = [loc for loc in job.get("locations") or [] if loc.get("countryAbbr") == "US"]
        if not us_locations:
            continue
        jobs.append(
            {
                "key": job["requisitionID"],
                "job_id": job["requisitionID"],
                "title": " ".join(job["title"].split()),
                "location": json_api.format_locations([loc.get("cityStateAbbr") or "" for loc in us_locations]),
                "posted": "",
                "url": urljoin(SITE_URL, job["originalURL"]),
            }
        )
    return jobs, search.get("totalJob")


async def fetch_page_html(page, runtime_config, url: str) -> str:
    page_num = json_api.page_num_from_url(url)
    print(f"[{runtime_config.slug}] Loading results page {page_num}")
    response = await json_api.request_with_retry(
        lambda: page.context.request.get(f"{SITE_URL}page/{page_num}{FILTERS}", timeout=30000)
    )
    if not response.ok:
        raise RuntimeError(f"T-Mobile search request failed with status {response.status}")
    return json_api.make_payload(*parse_page(await response.text()))


COMPANY = CompanyDefinition(
    slug="tmobile",
    display_name="T-Mobile",
    default_search_url=SITE_URL + FILTERS,
    default_max_pages=50,
    default_full_scrape_max_pages=50,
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
