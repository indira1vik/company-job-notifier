"""Deloitte US: technology and engineering jobs (Avature site, HTML pages).

The numbers in the search link are the site's own codes for the job areas.
The site shows 10 jobs a page and no posting dates.
"""

from bs4 import BeautifulSoup

from companies.platforms import json_api
from companies.base import CompanyDefinition
from core.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
)

PAGE_SIZE = 10
SEARCH_URL = (
    "https://apply.deloitte.com/en_US/careers/SearchJobs/"
    "?26444=%5B113185566%2C113185586%2C113185584%5D&26444_format=44221"
    f"&listFilterMode=1&jobRecordsPerPage={PAGE_SIZE}&sort=relevancy"
)


def parse_results(html: str) -> tuple[list[dict], int | None]:
    """Job records and the site's total from one page of search results."""
    jobs, total = [], None
    for card in BeautifulSoup(html, "lxml").select("article.article--result"):
        link = card.select_one("h3 a[href*='/JobDetail/']")
        if not link:
            continue
        if card.get("data-total", "").isdigit():
            total = int(card["data-total"])
        # "Deloitte US | Deloitte Consulting LLP | Hartford, Connecticut, United States"
        details = [span.get_text(" ", strip=True) for span in card.select(".article__header__text__subtitle span")]
        location = details[-1] if details else ""
        if location != "Multiple Locations" and not json_api.is_us_location(location):
            continue
        job_id = link["href"].rstrip("/").rsplit("/", 1)[-1]
        jobs.append(
            {
                "key": job_id,
                "job_id": job_id,
                "title": " ".join(link.get_text(" ", strip=True).split()),
                "location": location.replace(", United States", ""),
                "posted": "",
                "url": link["href"],
            }
        )
    return jobs, total


async def fetch_page_html(page, runtime_config, url: str) -> str:
    page_num = json_api.page_num_from_url(url)
    print(f"[{runtime_config.slug}] Loading results page {page_num}")
    response = await json_api.request_with_retry(
        lambda: page.context.request.get(f"{SEARCH_URL}&jobOffset={(page_num - 1) * PAGE_SIZE}", timeout=30000)
    )
    if not response.ok:
        raise RuntimeError(f"Deloitte search request failed with status {response.status}")
    jobs, total = parse_results(await response.text())
    if jobs and total is None:
        # Without the total only page 1 would be read, and nothing would show it.
        raise RuntimeError("Deloitte results page gave no total; the page has probably changed")
    return json_api.make_payload(jobs, total)


COMPANY = CompanyDefinition(
    slug="deloitte",
    display_name="Deloitte",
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
    # A page can hold no US job while later pages do.
    stop_on_empty_page=False,
    filters_locally=True,
    page_concurrency=4,
)
