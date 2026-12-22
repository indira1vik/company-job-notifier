"""Bloomberg: technology, engineering and data jobs in its US offices (Avature site, HTML pages).

The numbers in the search link are the site's own codes for the offices and job areas.
The site shows 12 jobs a page and no posting dates.
"""

import re

from bs4 import BeautifulSoup

from companies.platforms import json_api
from companies.base import CompanyDefinition
from core.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
)

PAGE_SIZE = 12
SEARCH_URL = (
    "https://bloomberg.avature.net/careers/SearchJobs/"
    "?1845=%5B162537%2C162508%2C162552%2C162483%2C162484%2C162522%5D&1845_format=3996"
    "&2562=%5B219293%2C219290%2C219313%5D&2562_format=6594"
    f"&listFilterMode=1&jobRecordsPerPage={PAGE_SIZE}&"
)
TOTAL_RE = re.compile(r"\d+\s*-\s*\d+ of ([\d,]+) results")


def parse_results(html: str) -> tuple[list[dict], int | None]:
    """Job records and the site's total from one page of search results."""
    soup = BeautifulSoup(html, "lxml")
    jobs = []
    for card in soup.select("article.article--result"):
        link = card.select_one("h3 a[href*='/JobDetail/']")
        if not link:
            continue
        job_id = link["href"].rstrip("/").rsplit("/", 1)[-1]
        location = card.select_one(".list-item-location")
        jobs.append(
            {
                "key": job_id,
                "job_id": job_id,
                "title": " ".join(link.get_text(" ", strip=True).split()),
                "location": location.get_text(" ", strip=True).replace(", United States of America", "") if location else "",
                "posted": "",
                "url": link["href"],
            }
        )
    total = TOTAL_RE.search(" ".join(soup.get_text(" ", strip=True).split()))
    return jobs, int(total.group(1).replace(",", "")) if total else None


async def fetch_page_html(page, runtime_config, url: str) -> str:
    page_num = json_api.page_num_from_url(url)
    print(f"[{runtime_config.slug}] Loading results page {page_num}")
    response = await json_api.request_with_retry(
        lambda: page.context.request.get(f"{SEARCH_URL}jobOffset={(page_num - 1) * PAGE_SIZE}", timeout=30000)
    )
    if not response.ok:
        raise RuntimeError(f"Bloomberg search request failed with status {response.status}")
    jobs, total = parse_results(await response.text())
    if jobs and total is None:
        # Without the total only page 1 would be read, and nothing would show it.
        raise RuntimeError("Bloomberg results page gave no total; the page has probably changed")
    return json_api.make_payload(jobs, total)


COMPANY = CompanyDefinition(
    slug="bloomberg",
    display_name="Bloomberg",
    default_search_url=SEARCH_URL,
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
    page_concurrency=4,
)
