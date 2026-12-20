"""Disney: www.disneycareers.com (Radancy TalentBrew) search results, filtered to the US.

Its Workday site, used before December 2026, now holds only a handful of jobs.
"""

from urllib.parse import urlencode

from bs4 import BeautifulSoup

from companies import json_api
from companies.base import CompanyDefinition
from companies.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    ENGINEERING_TITLE_KEYWORDS,
)

BASE_URL = "https://www.disneycareers.com"
PAGE_SIZE = 100


def _results_url(page_num: int) -> str:
    params = {
        "CurrentPage": page_num,
        "RecordsPerPage": PAGE_SIZE,
        "SearchResultsModuleName": "Search Results",
        "SearchFiltersModuleName": "Search Filters",
        "SearchType": 5,
        # Country facet: United States (GeoNames ID).
        "FacetFilters[0].ID": "6252001",
        "FacetFilters[0].FacetType": "2",
        "FacetFilters[0].Display": "United States",
        "FacetFilters[0].IsApplied": "true",
        "FacetFilters[0].FieldName": "",
    }
    return f"{BASE_URL}/en/search-jobs/results?{urlencode(params)}"


def parse_results(results_html: str) -> tuple[list[dict], int | None]:
    """Job records and the site's total from one page of search results."""
    soup = BeautifulSoup(results_html, "lxml")

    def text(link, selector: str) -> str:
        tag = link.select_one(selector)
        return " ".join(tag.get_text(" ", strip=True).split()) if tag else ""

    jobs = []
    for link in soup.select('#search-results-jobs a[href*="/job/"][data-job-id]'):
        title = text(link, "h2")
        if not title:
            continue
        jobs.append(
            {
                "key": link["data-job-id"],
                "job_id": link["data-job-id"],
                "title": title,
                "team": text(link, ".job-brand"),
                "location": text(link, ".job-location").replace(" ,", ","),
                "posted": text(link, ".job-date-posted"),
                "url": f"{BASE_URL}{link['href']}",
            }
        )
    total = soup.select_one("[data-total-results]")
    return jobs, int(total["data-total-results"]) if total else None


async def fetch_page_html(page, runtime_config, url: str) -> str:
    page_num = json_api.page_num_from_url(url)
    print(f"[{runtime_config.slug}] Loading Disney results page {page_num}")
    response = await json_api.request_with_retry(
        lambda: page.context.request.get(
            _results_url(page_num), headers={"X-Requested-With": "XMLHttpRequest"}, timeout=30000
        )
    )
    if not response.ok:
        raise RuntimeError(f"Disney search request failed with status {response.status}")
    return json_api.make_payload(*parse_results((await response.json()).get("results") or ""))


COMPANY = CompanyDefinition(
    slug="disney",
    display_name="Disney",
    default_search_url=f"{BASE_URL}/en/search-jobs",
    default_max_pages=30,
    default_full_scrape_max_pages=30,
    wait_selectors=(),
    build_search_url=json_api.build_search_url,
    parse_jobs=json_api.parse_jobs,
    get_total_pages=json_api.total_pages_getter(PAGE_SIZE),
    get_total_results=json_api.get_total_results,
    fetch_page_html=fetch_page_html,
    excluded_role_keywords=EXCLUDED_LEVEL_KEYWORDS,
    excluded_title_phrases=DEFAULT_EXCLUDED_TITLE_PHRASES,
    included_title_keywords=ENGINEERING_TITLE_KEYWORDS,
)
