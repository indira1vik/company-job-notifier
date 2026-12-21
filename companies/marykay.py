"""Mary Kay: the "Opportunities in IT" page of its job site (Oracle Taleo SelectMinds).

The jobs are in the page's HTML (one "job_list_row" each). The page shows the first page of
results only, which is enough for this small list; if it ever fills a page, the read is
reported as partial (see MAX_ON_PAGE).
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

SEARCH_URL = (
    "https://marykay.referrals.selectminds.com/et/Rk2qq3en/landingpages/"
    "information-services-amp-technology-opportunities-14"
)
JOB_ID_RE = re.compile(r"-(\d+)/?$")
# SelectMinds shows up to this many jobs per page.
MAX_ON_PAGE = 10


def _text(node, selector: str) -> str:
    tag = node.select_one(selector)
    return " ".join(tag.get_text(" ", strip=True).split()) if tag else ""


def parse_page(html: str) -> list[dict]:
    jobs = []
    for row in BeautifulSoup(html, "lxml").select(".job_list_row"):
        link = row.select_one("a.job_link")
        if not link:
            continue
        match = JOB_ID_RE.search(link.get("href") or "")
        title = " ".join(link.get_text(" ", strip=True).split())
        if not match or not title:
            continue
        jobs.append(
            {
                "key": match.group(1),
                "job_id": match.group(1),
                "title": title,
                "location": _text(row, ".jlr_location").lstrip("🔍").strip(),
                "posted": _text(row, ".job_post_date .field_value"),
                "url": link["href"],
            }
        )
    return jobs


async def fetch_page_html(page, runtime_config, url: str) -> str:
    print(f"[{runtime_config.slug}] Loading the IT opportunities page")
    response = await json_api.request_with_retry(lambda: page.context.request.get(SEARCH_URL, timeout=30000))
    if not response.ok:
        raise RuntimeError(f"Mary Kay page request failed with status {response.status}")
    html = await response.text()
    if "job_list" not in html:
        raise RuntimeError("Mary Kay page has no job list; the page has probably changed")
    jobs = parse_page(html)
    if len(jobs) >= MAX_ON_PAGE:
        raise RuntimeError(f"Mary Kay lists {len(jobs)}+ IT jobs; only the first page can be read, add paging")
    return json_api.make_payload(jobs, len(jobs))


COMPANY = CompanyDefinition(
    slug="marykay",
    display_name="Mary Kay",
    default_search_url=SEARCH_URL,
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
    # The IT list can be empty.
    allow_empty_results=True,
)
