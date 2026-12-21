"""Amazon jobs via the amazon.jobs search JSON endpoint (newest first).

Reads Amazon's US "Corporate" jobs: the list Amazon's job site (atoz.amazon) shows with
country USA and category Corporate. The site's own page is built in the browser, so the bot
reads the same list from the amazon.jobs data feed with the matching filters: country USA
and job function "Corporate".

The endpoint returns at most 10,000 results for one search, and the US corporate list is
just above that, so it is read in parts: non-manager jobs, then manager jobs.
"""

import json
import math
import re

from companies.platforms import json_api
from companies.base import CompanyDefinition
from core.filters import (
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
    EXCLUDED_LEVEL_KEYWORDS,
)

AMAZON_BASE_URL = "https://www.amazon.jobs"
AMAZON_API_URL = f"{AMAZON_BASE_URL}/en/search.json"
# The same search on Amazon's job site, to open in a browser (atoz.amazon.work is the
# employee version of this site and asks for a login).
AMAZON_SEARCH_URL = (
    "https://atoz.amazon/en-us/jobs/search?sort=RECENT&filters="
    "%5B%7B%22filterName%22%3A%22country%22%2C%22filterValues%22%3A%5B%22USA%22%5D%7D%2C"
    "%7B%22filterName%22%3A%22functionCategory%22%2C%22filterValues%22%3A%5B%22Corporate%22%5D%7D%5D"
)
PAGE_SIZE = 50
MAX_RESULTS = 10000
FILTERS = (
    ("sort", "recent"),
    ("normalized_country_code[]", "USA"),
    ("job_function_id[]", "job_function_corporate_80rdb4"),
)
# Each part must stay under MAX_RESULTS; together they cover the whole list.
PARTS = (
    (("is_manager[]", "0"),),
    (("is_manager[]", "1"),),
)

# Pages per part, worked out when page 1 is read (page 1 is always read first).
_part_pages: list[int] = []


async def _search(page, part: int, offset: int, limit: int = PAGE_SIZE) -> dict:
    params = [*FILTERS, *PARTS[part], ("offset", str(offset)), ("result_limit", str(limit))]
    query = "&".join(f"{key}={value}" for key, value in params)
    response = await json_api.request_with_retry(
        lambda: page.context.request.get(f"{AMAZON_API_URL}?{query}", timeout=30000)
    )
    if not response.ok:
        raise RuntimeError(f"Amazon API request failed with status {response.status}")
    return await response.json()


def _page_location(page_num: int) -> tuple[int, int] | None:
    """(part, page within the part) for an overall page number; None past the last page."""
    for part, pages in enumerate(_part_pages):
        if page_num <= pages:
            return part, page_num
        page_num -= pages
    return None


async def fetch_page_html(page, runtime_config, url: str) -> str:
    page_num = json_api.page_num_from_url(url)
    print(f"[{runtime_config.slug}] Loading Amazon API page {page_num}")
    total = None
    if page_num == 1:
        data = await _search(page, 0, 0)
        hits = [int(data.get("hits") or 0)]
        for part in range(1, len(PARTS)):
            hits.append(int((await _search(page, part, 0, limit=1)).get("hits") or 0))
        _part_pages[:] = [math.ceil(min(count, MAX_RESULTS) / PAGE_SIZE) for count in hits]
        # One extra page past the end reports a part that outgrew the limit (see below).
        too_big = [index for index, count in enumerate(hits) if count >= MAX_RESULTS]
        total = {"hits": sum(hits), "pages": sum(_part_pages) + (1 if too_big else 0)}
        print(f"[{runtime_config.slug}] Jobs per part: {hits}")
    else:
        location = _page_location(page_num)
        if location is None:
            # Raised only after every other page was read, so their jobs are kept.
            raise RuntimeError(
                f"A part of the Amazon list has {MAX_RESULTS:,}+ jobs and only the first "
                f"{MAX_RESULTS:,} can be read; split PARTS in companies/amazon.py further"
            )
        part, part_page = location
        data = await _search(page, part, (part_page - 1) * PAGE_SIZE)

    jobs = []
    for job in data.get("jobs") or []:
        job_id = str(job.get("id_icims") or "").strip()
        title = str(job.get("title") or "").strip()
        if not job_id or not title:
            continue
        jobs.append(
            {
                "key": job_id,
                "job_id": job_id,
                "title": title,
                "location": re.sub(r",\s*USA$", "", job.get("normalized_location") or job.get("location") or ""),
                "posted": " ".join(str(job.get("posted_date") or "").split()),
                "url": f"{AMAZON_BASE_URL}{job.get('job_path') or f'/en/jobs/{job_id}'}",
            }
        )
    if not total:
        return json_api.make_payload(jobs, None)
    return json.dumps({"total": total["hits"], "pages": total["pages"], "jobs": jobs})


def get_total_pages(payload: str) -> int | None:
    try:
        pages = json.loads(payload).get("pages")
    except (json.JSONDecodeError, AttributeError):
        return None
    return pages if isinstance(pages, int) and pages > 0 else None


COMPANY = CompanyDefinition(
    slug="amazon",
    display_name="Amazon",
    default_search_url=AMAZON_SEARCH_URL,
    # amazon.jobs "recent" order is not by post date (new jobs show up hundreds of
    # places down), so every run reads all pages (~10,600 jobs, a few minutes).
    default_max_pages=250,
    default_full_scrape_max_pages=250,
    wait_selectors=(),
    build_search_url=json_api.build_search_url,
    parse_jobs=json_api.parse_jobs,
    get_total_pages=get_total_pages,
    get_total_results=json_api.get_total_results,
    fetch_page_html=fetch_page_html,
    excluded_role_keywords=EXCLUDED_LEVEL_KEYWORDS,
    excluded_title_phrases=DEFAULT_EXCLUDED_TITLE_PHRASES,
    included_title_keywords=WANTED_TITLE_KEYWORDS,
    page_concurrency=4,
)
