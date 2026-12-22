"""Adapter for Phenom career sites (jobs.cvshealth.com, careers.mastercard.com) via the search data
feed behind their search page.

The search page loads its results from POST /widgets ("refineSearch"). The bot sends the same
search: the keyword from the search URL (if any), one country, newest first, 100 jobs a request.
"""

import re
from urllib.parse import parse_qs, urlsplit

from companies.base import CompanyDefinition
from companies.platforms import json_api
from core.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
)

PAGE_SIZE = 100


def _keyword(url: str) -> str:
    return (parse_qs(urlsplit(url).query).get("keywords") or [""])[0]


def phenom_company(
    *,
    slug: str,
    display_name: str,
    base_url: str,
    ref_num: str,
    country: str,
    search_url: str,
    category: str = "",
    shares_jobs_with: tuple[str, ...] = (),
    default_full_scrape_max_pages: int = 30,
) -> CompanyDefinition:
    """
    base_url: the careers site, e.g. "https://jobs.cvshealth.com".
    ref_num: the site's Phenom ID ("refNum" in the page's requests), e.g. "CVSCHLUS".
    country: the site's name for the country to keep, e.g. "United States".
    search_url: the search page; its "keywords=" (if any) is the keyword searched.
    category: the site's name for the one job category to keep (default: all).
    """
    api_url = f"{base_url}/widgets"

    def job_url(job_id: str, title: str) -> str:
        return f"{base_url}/us/en/job/{job_id}/{re.sub(r'[^A-Za-z0-9]+', '-', title).strip('-')}"

    async def fetch_page_html(page, runtime_config, url: str) -> str:
        page_num = json_api.page_num_from_url(url)
        print(f"[{runtime_config.slug}] Loading search data page {page_num}")
        body = {
            "ddoKey": "refineSearch",
            "keywords": _keyword(runtime_config.search_url),
            "selected_fields": {"country": [country], **({"category": [category]} if category else {})},
            "sortBy": "Most recent",
            "from": (page_num - 1) * PAGE_SIZE,
            "size": PAGE_SIZE,
            "jobs": True,
            "counts": True,
            "all_fields": ["country", "category"] if category else ["country"],
            "subsearch": "",
            "clearAll": False,
            "jdsource": "facets",
            "isSliderEnable": False,
            "global": True,
            "pageName": "search-results",
            "pageId": "page10",
            "siteType": "external",
            "lang": "en_us",
            "deviceType": "desktop",
            "country": "us",
            "refNum": ref_num,
        }
        response = await json_api.request_with_retry(
            lambda: page.context.request.post(api_url, data=body, timeout=30000)
        )
        if not response.ok:
            raise RuntimeError(f"{display_name} search request failed with status {response.status}")
        result = (await response.json()).get("refineSearch") or {}

        jobs = []
        for job in (result.get("data") or {}).get("jobs") or []:
            job_id = str(job.get("reqId") or job.get("jobId") or "").strip()
            title = " ".join(str(job.get("title") or "").split())
            if not job_id or not title:
                continue
            locations = job.get("multi_location") or [job.get("location") or ""]
            jobs.append(
                {
                    "key": job_id,
                    "job_id": job_id,
                    "title": title,
                    "team": job.get("category") or "",
                    "location": json_api.format_locations(
                        [" ".join(re.sub(rf",\s*{re.escape(country)}(, \d+)?$", "", loc).split()) for loc in locations]
                    ),
                    "posted": str(job.get("postedDate") or "")[:10],
                    "url": job_url(job_id, title),
                }
            )
        return json_api.make_payload(jobs, result.get("totalHits"))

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
        shares_jobs_with=shares_jobs_with,
    )
