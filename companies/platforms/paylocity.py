"""Adapter for Paylocity job boards (recruiting.paylocity.com): the job list is embedded in the
board page as "pageData = {...}"."""

import json
import re

from companies.platforms import json_api
from companies.base import CompanyDefinition
from core.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
)

BASE_URL = "https://recruiting.paylocity.com"
_PAGE_DATA_RE = re.compile(r"pageData\s*=\s*(\{.*?\});\s*$", re.S | re.M)


def parse_board(html: str) -> list[dict]:
    match = _PAGE_DATA_RE.search(html)
    if not match:
        raise RuntimeError("Paylocity board has no embedded job data; the page has probably changed")
    jobs = []
    for job in json.loads(match.group(1)).get("Jobs") or []:
        job_id = str(job.get("JobId") or "").strip()
        title = " ".join(str(job.get("JobTitle") or "").split())
        if not job_id or not title:
            continue
        place = job.get("JobLocation") or {}
        location = ", ".join(part for part in (place.get("City"), place.get("State")) if part)
        if job.get("IsRemote"):
            location = f"{location} (remote)" if location else "Remote"
        jobs.append(
            {
                "key": job_id,
                "job_id": job_id,
                "title": title,
                "team": job.get("HiringDepartment") or "",
                "location": location,
                "country": place.get("Country") or "",
                "posted": str(job.get("PublishedDate") or "")[:10],
                "url": f"{BASE_URL}/Recruiting/Jobs/Details/{job_id}",
            }
        )
    return jobs


def paylocity_company(*, slug: str, display_name: str, board_url: str) -> CompanyDefinition:
    """board_url: the company's Paylocity job board, .../recruiting/jobs/All/<company id>/<NAME>."""

    async def fetch_page_html(page, runtime_config, url: str) -> str:
        print(f"[{runtime_config.slug}] Loading Paylocity board")
        response = await json_api.request_with_retry(lambda: page.context.request.get(board_url, timeout=30000))
        if not response.ok:
            raise RuntimeError(f"Paylocity board request failed with status {response.status}")
        jobs = [job for job in parse_board(await response.text()) if job.pop("country") in ("USA", "")]
        return json_api.make_payload(jobs, len(jobs))

    return CompanyDefinition(
        slug=slug,
        display_name=display_name,
        default_search_url=board_url,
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
        included_title_keywords=WANTED_TITLE_KEYWORDS,
        # A small board can have no openings at all.
        allow_empty_results=True,
    )
