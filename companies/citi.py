"""Citi: the Technology category of jobs.citi.com, US jobs only (Radancy site).

The site's robots.txt asks bots to stay off its /search-jobs/ addresses, so this reads the
category's own pages (15 jobs each, every country) and keeps the US ones. No posting dates.
"""

import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from companies.platforms import json_api
from companies.base import CompanyDefinition
from core.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
)

SEARCH_URL = "https://jobs.citi.com/category/technology-jobs/287/19627/1"
PAGE_SIZE = 15


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def parse_page(html: str) -> tuple[list[dict], int | None]:
    """The page's US jobs, and the category's total in every country."""
    soup = BeautifulSoup(html, "lxml")
    # A job in "Multiple Locations" only names its main city in its link; the page's
    # city filter tells which cities are in the US.
    us_cities = {
        _slug(tag["data-display"].split(",")[0])
        for tag in soup.select("[data-display$=', United States']")
    }
    jobs = []
    for link in soup.select("a.sr-job-item__link[data-job-id]"):
        card = link.find_parent("li")
        tag = card.select_one(".sr-job-location") if card else None
        location = tag.get_text(" ", strip=True) if tag else ""
        city = link["href"].strip("/").split("/")[1]
        if location == "Multiple Locations":
            if city not in us_cities:
                continue
            location = f"{city.replace('-', ' ').title()}; more"
        elif not json_api.is_us_location(location):
            continue
        jobs.append(
            {
                "key": link["data-job-id"],
                "job_id": link["data-job-id"],
                "title": " ".join(link.get_text(" ", strip=True).split()),
                "location": location.replace(", United States", ""),
                "posted": "",
                "url": urljoin(SEARCH_URL, link["href"]),
            }
        )
    total = soup.select_one("[data-total-results]")
    return jobs, int(total["data-total-results"]) if total else None


async def fetch_page_html(page, runtime_config, url: str) -> str:
    page_num = json_api.page_num_from_url(url)
    print(f"[{runtime_config.slug}] Loading category page {page_num}")
    response = await json_api.request_with_retry(
        lambda: page.context.request.get(f"{SEARCH_URL}/{page_num}", timeout=30000)
    )
    if not response.ok:
        raise RuntimeError(f"Citi category page failed with status {response.status}")
    jobs, total = parse_page(await response.text())
    if total is None:
        raise RuntimeError("Citi category page has no results list; the page has probably changed")
    return json_api.make_payload(jobs, total)


COMPANY = CompanyDefinition(
    slug="citi",
    display_name="Citi",
    default_search_url=SEARCH_URL,
    # About 970 jobs worldwide, 15 a page: 65 pages.
    default_max_pages=200,
    default_full_scrape_max_pages=200,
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
