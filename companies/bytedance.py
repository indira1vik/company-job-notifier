"""ByteDance graduate jobs (joinbytedance.com), from the job search API behind the page.

The link's filter recruitment_id_list=201 is "Graduates". The API has no country filter that
matches the link, so the bot reads the whole list (about 200 jobs) and keeps the US ones.
"""

import json

from companies.platforms import json_api
from companies.base import CompanyDefinition
from core.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
)

SEARCH_URL = (
    "https://joinbytedance.com/search?recruitment_id_list=201&job_category_id_list="
    "&subject_id_list=&location_code_list=&keyword=&limit=12&offset=0"
)
API_URL = "https://jobs.bytedance.com/api/v1/public/supplier/search/job/posts"
HEADERS = {"content-type": "application/json", "website-path": "en", "x-tt-env": "boe_epam_api"}
PAGE_SIZE = 100
COUNTRY = "United States of America"


def _place(city: dict | None) -> tuple[str, str]:
    """(city name, country name) from a nested city -> state -> country record."""
    name = (city or {}).get("en_name") or ""
    while city and city.get("parent"):
        city = city["parent"]
    return name, (city or {}).get("en_name") or ""


async def fetch_page_html(page, runtime_config, url: str) -> str:
    page_num = json_api.page_num_from_url(url)
    print(f"[{runtime_config.slug}] Loading ByteDance API page {page_num}")
    body = {
        "recruitment_id_list": ["201"],
        "job_category_id_list": [],
        "subject_id_list": [],
        "location_code_list": [],
        "keyword": "",
        "limit": PAGE_SIZE,
        "offset": (page_num - 1) * PAGE_SIZE,
    }
    response = await json_api.request_with_retry(
        lambda: page.context.request.post(API_URL, headers=HEADERS, data=json.dumps(body), timeout=30000)
    )
    if not response.ok:
        raise RuntimeError(f"ByteDance API request failed with status {response.status}")
    data = (await response.json()).get("data") or {}

    jobs = []
    for post in data.get("job_post_list") or []:
        job_id = str(post.get("id") or "").strip()
        title = " ".join(str(post.get("title") or "").split())
        city, country = _place(post.get("city_info"))
        if not job_id or not title or country != COUNTRY:
            continue
        jobs.append(
            {
                "key": job_id,
                "job_id": post.get("code") or job_id,
                "title": title,
                "team": ((post.get("job_category") or {}).get("en_name")) or "",
                "location": city,
                "posted": "",
                "url": f"https://joinbytedance.com/search/{job_id}",
            }
        )
    return json_api.make_payload(jobs, data.get("count"))


COMPANY = CompanyDefinition(
    slug="bytedance",
    display_name="ByteDance",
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
    # The site's total counts every country; the bot keeps only the US jobs.
    filters_locally=True,
    # A page can hold only non-US jobs while later pages have US ones.
    stop_on_empty_page=False,
)
