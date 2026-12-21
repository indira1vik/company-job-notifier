"""Adapter for Radancy (TalentBrew) career sites, e.g. disneycareers.com, jobs.comcast.com.

These sites load their search results as HTML from /search-jobs/results. The bot asks for
100 jobs a page with the site's Country filter set to the United States (GeoNames ID 6252001).
"""

from urllib.parse import urlencode, urljoin

from bs4 import BeautifulSoup

from companies.platforms import json_api
from companies.base import CompanyDefinition
from core.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
)

PAGE_SIZE = 100
UNITED_STATES = ("6252001", "United States")


def _text(node, selector: str) -> str:
    tag = node.select_one(selector)
    return " ".join(tag.get_text(" ", strip=True).split()) if tag else ""


def parse_results(results_html: str, site_url: str) -> tuple[list[dict], int | None]:
    """Job records and the site's total from one page of search results."""
    soup = BeautifulSoup(results_html, "lxml")
    jobs = []
    for link in soup.select('#search-results-list a[href*="/job/"][data-job-id], #search-results-jobs a[href*="/job/"][data-job-id]'):
        title = _text(link, "h2") or _text(link, "h3") or " ".join(link.get_text(" ", strip=True).split())
        if not title:
            continue
        # The details are inside the link on some sites and next to it on others.
        card = link if link.select_one(".job-location") else link.parent
        jobs.append(
            {
                "key": link["data-job-id"],
                "job_id": link["data-job-id"],
                "title": title,
                "team": _text(card, ".job-brand") or _text(card, ".job-category"),
                "location": _text(card, ".job-location").replace(" ,", ","),
                "posted": _text(card, ".job-date-posted") or _text(card, ".job-date"),
                "url": urljoin(site_url, link["href"]),
            }
        )
    total = soup.select_one("[data-total-results]")
    return jobs, int(total["data-total-results"]) if total else None


def radancy_company(
    *,
    slug: str,
    display_name: str,
    site_url: str,
    search_url: str,
    country: tuple[str, str] = UNITED_STATES,
    default_full_scrape_max_pages: int = 30,
) -> CompanyDefinition:
    """
    site_url: the site's base, e.g. "https://jobs.comcast.com" (with "/en" if its pages have it).
    search_url: the same search on the site, to open in a browser.
    country: (GeoNames ID, name) for the Country filter.
    """
    results_url = f"{site_url.rstrip('/')}/search-jobs/results"

    def page_url(page_num: int) -> str:
        params = {
            "CurrentPage": page_num,
            "RecordsPerPage": PAGE_SIZE,
            "SearchResultsModuleName": "Search Results",
            "SearchFiltersModuleName": "Search Filters",
            "SearchType": 5,
            "FacetFilters[0].ID": country[0],
            "FacetFilters[0].FacetType": "2",
            "FacetFilters[0].Display": country[1],
            "FacetFilters[0].IsApplied": "true",
            "FacetFilters[0].FieldName": "",
        }
        return f"{results_url}?{urlencode(params)}"

    async def fetch_page_html(page, runtime_config, url: str) -> str:
        page_num = json_api.page_num_from_url(url)
        print(f"[{runtime_config.slug}] Loading results page {page_num}")
        response = await json_api.request_with_retry(
            lambda: page.context.request.get(
                page_url(page_num), headers={"X-Requested-With": "XMLHttpRequest"}, timeout=30000
            )
        )
        if not response.ok:
            raise RuntimeError(f"{display_name} search request failed with status {response.status}")
        results = (await response.json()).get("results") or ""
        return json_api.make_payload(*parse_results(results, site_url))

    return CompanyDefinition(
        slug=slug,
        display_name=display_name,
        default_search_url=search_url,
        default_max_pages=default_full_scrape_max_pages,
        default_full_scrape_max_pages=default_full_scrape_max_pages,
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
