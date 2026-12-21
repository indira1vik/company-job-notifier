"""Best Buy: the "Digital and Technology" jobs on its job site (Infinite BrassRing).

The search needs a token from the site's home page, so the bot loads that page first. It uses
the request behind "Show more jobs": the first-page request ignores the page number.
BrassRing gives a "last updated" date only, not the first posting date.
"""

import html
import re
from datetime import datetime

from companies.platforms import json_api
from companies.base import CompanyDefinition
from core.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
)

PARTNER_ID, SITE_ID = 25632, 5649
SITE_URL = f"https://sjobs.brassring.com/TGnewUI/Search/Home/Home?partnerid={PARTNER_ID}&siteid={SITE_ID}"
SEARCH_URL = (
    f"{SITE_URL}#Job%20Category=&Job%20Level=&Employment%20Category=&Brand="
    "&Job%20Search%20Categories=Digital%20and%20Technology"
    "&Location%20Number=&Auto%20req%20ID=&Language=&keyWordSearch=&locationSearch="
)
API_URL = "https://sjobs.brassring.com/TgNewUI/Search/Ajax/ProcessSortAndShowMoreJobs"
# "Job Search Categories" = "Digital and Technology" (field and code from the site's search form).
CATEGORY_FIELD, CATEGORY_CODE = "FORMTEXT27", "IT"
PAGE_SIZE = 50
TOKEN_RE = re.compile(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"')


def _iso_date(value: str) -> str:
    """"18-Dec-2026" -> "2026-12-18"."""
    try:
        return datetime.strptime(value, "%d-%b-%Y").date().isoformat()
    except ValueError:
        return value


def parse_results(data: dict) -> list[dict]:
    jobs = []
    for job in (data.get("Jobs") or {}).get("Job") or []:
        fields = {
            field.get("QuestionName"): html.unescape(str(field.get("Value") or "")).strip()
            for field in job.get("Questions") or []
        }
        job_id, title = fields.get("reqid"), " ".join((fields.get("jobtitle") or "").split())
        if not job_id or not title:
            continue
        jobs.append(
            {
                "key": job_id,
                "job_id": job_id,
                "title": title,
                "location": ", ".join(part for part in (fields.get("formtext12"), fields.get("formtext10")) if part),
                "posted": _iso_date(fields.get("lastupdated") or ""),
                "url": job.get("Link") or SITE_URL,
            }
        )
    return jobs


async def fetch_page_html(page, runtime_config, url: str) -> str:
    page_num = json_api.page_num_from_url(url)
    print(f"[{runtime_config.slug}] Loading search page {page_num}")
    request = page.context.request
    home = await json_api.request_with_retry(lambda: request.get(SITE_URL, timeout=30000))
    token = TOKEN_RE.search(await home.text()) if home.ok else None
    if not token:
        raise RuntimeError(f"Best Buy home page gave no search token (status {home.status})")
    body = {
        "PartnerId": PARTNER_ID,
        "SiteId": SITE_ID,
        "Keyword": [""],
        "Location": [""],
        "FacetFilterFields": {"Facet": []},
        "SortType": "LastUpdated",
        "PageNumber": page_num,
        "PowerSearchOptions": {
            "PowerSearchOption": [
                {"VerityZone": CATEGORY_FIELD, "Type": "multi-select", "OptionCodes": [CATEGORY_CODE]}
            ]
        },
    }
    response = await json_api.request_with_retry(
        lambda: request.post(
            API_URL,
            data=body,
            headers={"RFT": html.unescape(token.group(1)), "X-Requested-With": "XMLHttpRequest"},
            timeout=30000,
        )
    )
    if not response.ok:
        raise RuntimeError(f"Best Buy search request failed with status {response.status}")
    data = await response.json()
    if data.get("JobsCount") is None:
        raise RuntimeError("Best Buy search gave no job count; the site has probably changed")
    return json_api.make_payload(parse_results(data), data["JobsCount"])


COMPANY = CompanyDefinition(
    slug="bestbuy",
    display_name="Best Buy",
    default_search_url=SEARCH_URL,
    default_max_pages=10,
    default_full_scrape_max_pages=10,
    wait_selectors=(),
    build_search_url=json_api.build_search_url,
    parse_jobs=json_api.parse_jobs,
    get_total_pages=json_api.total_pages_getter(PAGE_SIZE),
    get_total_results=json_api.get_total_results,
    fetch_page_html=fetch_page_html,
    excluded_role_keywords=EXCLUDED_LEVEL_KEYWORDS,
    excluded_title_phrases=DEFAULT_EXCLUDED_TITLE_PHRASES,
    included_title_keywords=WANTED_TITLE_KEYWORDS,
    # The tech list is small (8 jobs in Dec 2026) and could be empty.
    allow_empty_results=True,
)
