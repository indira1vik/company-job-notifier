"""Atlassian: its careers page embeds every open job as JSON in the HTML."""

import json

from companies import json_api
from companies.base import CompanyDefinition
from companies.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    ENGINEERING_TITLE_KEYWORDS,
)

SITE_URL = "https://www.atlassian.com/company/careers/all-jobs"
DETAILS_URL = "https://www.atlassian.com/company/careers/details"


def _clean_location(location: str) -> str:
    """"Seattle - United States -   Seattle, Washington  United States" -> "Seattle, United States"."""
    parts = [part.strip() for part in location.split(" - ")]
    return ", ".join(parts[:2]) if len(parts) >= 2 else location.strip()


def extract_postings(page_html: str) -> list[dict]:
    """The job list from the page's "careersGallery" block."""
    gallery = page_html.find('"type":"careersGallery"')
    start = page_html.find('"value":[', gallery)
    if gallery < 0 or start < 0:
        raise RuntimeError("Atlassian's job list was not found in its careers page; the format has changed")
    entries, _ = json.JSONDecoder().raw_decode(page_html, start + len('"value":'))
    return [entry.get("fields") or {} for entry in entries]


def to_jobs(postings: list[dict]) -> list[dict]:
    """US postings as job records."""
    jobs = []
    for posting in postings:
        locations = [loc for loc in posting.get("locations") or [] if "United States" in loc]
        job_id = str(posting.get("id") or "").strip()
        title = str(posting.get("title") or "").strip()
        if not locations or not job_id or not title:
            continue
        jobs.append(
            {
                "key": job_id,
                "job_id": job_id,
                "title": title,
                "team": posting.get("category") or "",
                "location": json_api.format_locations([_clean_location(loc) for loc in locations]),
                "posted": "",
                "url": f"{DETAILS_URL}/{job_id}",
            }
        )
    return jobs


async def fetch_page_html(page, runtime_config, url: str) -> str:
    print(f"[{runtime_config.slug}] Loading Atlassian careers page: {SITE_URL}")
    response = await page.context.request.get(SITE_URL, timeout=30000)
    if not response.ok:
        raise RuntimeError(f"Atlassian careers page request failed with status {response.status}")
    jobs = to_jobs(extract_postings(await response.text()))
    return json_api.make_payload(jobs, len(jobs))


COMPANY = CompanyDefinition(
    slug="atlassian",
    display_name="Atlassian",
    default_search_url=SITE_URL,
    default_max_pages=1,
    default_full_scrape_max_pages=1,
    wait_selectors=(),
    build_search_url=json_api.build_search_url,
    parse_jobs=json_api.parse_jobs,
    get_total_pages=lambda payload: 1,
    get_total_results=json_api.get_total_results,
    fetch_page_html=fetch_page_html,
    excluded_role_keywords=EXCLUDED_LEVEL_KEYWORDS,
    excluded_title_phrases=DEFAULT_EXCLUDED_TITLE_PHRASES,
    included_title_keywords=ENGINEERING_TITLE_KEYWORDS,
)
