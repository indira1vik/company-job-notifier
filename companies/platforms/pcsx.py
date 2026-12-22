"""Adapter for Eightfold "PCSX" career sites (apply.careers.microsoft.com, apply.starbucks.com,
paypal.eightfold.ai) via the search API the careers page uses.

The API only answers requests made with the page's session, so the careers page is loaded
once per run and each results page is fetched from inside it.
"""

import json
from datetime import datetime, timezone
from urllib.parse import urlencode

from playwright.async_api import TimeoutError as PlaywrightTimeout

from companies.platforms import json_api
from companies.base import CompanyDefinition
from core.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
)

PAGE_SIZE = 10  # fixed by the API
COUNTRY_NAMES = ("United States", "United States of America")


def _format_location(location: str) -> str:
    """"United States, Washington, Redmond" or "Redmond, Washington, United States of America" -> "Redmond, Washington"."""
    parts = [part.strip() for part in location.split(",") if part.strip()]
    if len(parts) > 1 and parts[-1] in COUNTRY_NAMES:
        return ", ".join(dict.fromkeys(parts[:-1]))
    if parts and parts[0] in COUNTRY_NAMES:
        parts = parts[1:]
    return ", ".join(dict.fromkeys(reversed(parts)))


def pcsx_company(
    *,
    slug: str,
    display_name: str,
    base_url: str,
    domain: str,
    filters: list[tuple[str, str]],
    search_url: str,
    default_full_scrape_max_pages: int = 400,
) -> CompanyDefinition:
    """
    base_url: the careers site, e.g. "https://apply.starbucks.com".
    domain: the company's domain the site uses, e.g. "starbucks.com".
    filters: the search's filters as they appear in search_url, e.g.
        [("location", "United States"), ("filter_job_category", "technology")].
    search_url: the same search on the careers site, to open in a browser.
    """
    careers_url = f"{base_url}/careers?domain={domain}"
    # Newest first; the bot reads every page anyway.
    query_filters = [("domain", domain), ("query", ""), *filters, ("sort_by", "timestamp")]

    async def ensure_careers_page(page) -> None:
        if page.url.startswith(base_url):
            return
        for attempt in range(1, 3):
            try:
                await page.goto(careers_url, wait_until="domcontentloaded", timeout=45000)
                await page.wait_for_timeout(3000)
                return
            except PlaywrightTimeout:
                if attempt == 2:
                    raise

    async def fetch_page_html(page, runtime_config, url: str) -> str:
        page_num = json_api.page_num_from_url(url)
        print(f"[{runtime_config.slug}] Loading search page {page_num}")
        await ensure_careers_page(page)
        query = urlencode(query_filters + [("start", (page_num - 1) * PAGE_SIZE)])
        status, body = await page.evaluate(
            "async (q) => { const r = await fetch('/api/pcsx/search?' + q); return [r.status, await r.text()]; }",
            query,
        )
        if status != 200:
            raise RuntimeError(f"{display_name} search request failed with status {status}")
        data = json.loads(body).get("data") or {}

        jobs = []
        for position in data.get("positions") or []:
            job_id = str(position.get("id") or "").strip()
            title = str(position.get("name") or "").strip()
            if not job_id or not title:
                continue
            posted = position.get("postedTs")
            jobs.append(
                {
                    "key": job_id,
                    "job_id": position.get("displayJobId") or job_id,
                    "title": title,
                    "team": position.get("department") or "",
                    "location": json_api.format_locations(
                        [_format_location(loc) for loc in position.get("locations") or []]
                    ),
                    "posted": (
                        datetime.fromtimestamp(posted, tz=timezone.utc).date().isoformat() if posted else ""
                    ),
                    "url": f"{base_url}{position.get('positionUrl') or f'/careers/job/{job_id}'}",
                }
            )
        return json_api.make_payload(jobs, data.get("count"))

    return CompanyDefinition(
        slug=slug,
        display_name=display_name,
        default_search_url=search_url,
        default_max_pages=8,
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
        page_concurrency=4,
    )
