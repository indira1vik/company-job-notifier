"""Simplify's public list of new-grad jobs on GitHub: many companies in one JSON file."""

import re
from datetime import datetime, timezone
from urllib.parse import urlsplit

from companies.base import CompanyDefinition
from companies.platforms import json_api
from core.filters import DEFAULT_EXCLUDED_TITLE_PHRASES, EXCLUDED_LEVEL_KEYWORDS, WANTED_TITLE_KEYWORDS

LIST_URL = "https://raw.githubusercontent.com/SimplifyJobs/New-Grad-Positions/dev/.github/scripts/listings.json"

# Companies the bot reads itself, where the list's name differs from the bot's.
OTHER_NAMES = {
    "hpinc": "hp",
    "hewlettpackard": "hp",
    "hewlettpackardhp": "hp",
    "delltechnologies": "dell",
    "fordmotorcompany": "ford",
    "thewaltdisneycompany": "disney",
    "thehomedepot": "homedepot",
    "verizoncommunications": "verizon",
    "paramountglobal": "paramount",
}
# Workday behind Cloudflare: the bot can rarely read these, so the list fills in for them.
RARELY_READ = (
    "cisco", "hp", "nvidia", "samsung", "intel", "redhat", "yahoo", "paloalto",
    "adobe", "statestreet", "workiva", "voya", "workday", "visa", "invesco",
)  # fmt: skip
_US_SHORT_NAMES = re.compile(r"^(?:NYC|SF|LA|South SF)$")


def _normalize(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _bot_company(name: str) -> str:
    """The slug of the bot's own adapter for a company, or ""."""
    from companies.registry import COMPANIES  # the registry imports this file

    name = _normalize(name)
    slugs = {_normalize(company.display_name): slug for slug, company in COMPANIES.items()}
    return OTHER_NAMES.get(name) or slugs.get(name, "")


def _site_job_id(url: str) -> str:
    """The ID the company's own adapter uses: ".../Software-Engineer_JR2031573-1" -> "JR2031573"."""
    return re.sub(r"-\d{1,2}$", "", urlsplit(url).path.rstrip("/").split("/")[-1].rsplit("_", 1)[-1])


def _is_us(location: str) -> bool:
    return bool(_US_SHORT_NAMES.match(location)) or json_api.is_us_location(location)


def to_jobs(listings: list[dict]) -> list[dict]:
    """Open US jobs, without the companies the bot already reads well."""
    jobs = []
    for listing in listings:
        locations = [location for location in listing.get("locations") or [] if _is_us(location)]
        url = listing.get("url") or ""
        if not (listing.get("active") and listing.get("is_visible", True) and locations and url):
            continue
        slug = _bot_company(listing.get("company_name") or "")
        if slug and slug not in RARELY_READ:
            continue
        posted = listing.get("date_posted")
        jobs.append(
            {
                "key": _site_job_id(url) if slug else listing["id"],
                "title": (listing.get("title") or "").strip(),
                "company": (listing.get("company_name") or "").strip(),
                "location": json_api.format_locations(locations),
                "posted": datetime.fromtimestamp(posted, tz=timezone.utc).date().isoformat() if posted else "",
                "url": url,
            }
        )
    return jobs


async def fetch_page_html(page, runtime_config, url: str) -> str:
    print(f"[{runtime_config.slug}] Loading {LIST_URL}")
    response = await json_api.request_with_retry(lambda: page.context.request.get(LIST_URL, timeout=60000))
    if not response.ok:
        raise RuntimeError(f"Simplify list request failed with status {response.status}")
    jobs = to_jobs(await response.json())
    return json_api.make_payload(jobs, len(jobs))


COMPANY = CompanyDefinition(
    slug="simplify",
    display_name="Simplify new-grad list",
    default_search_url="https://github.com/SimplifyJobs/New-Grad-Positions",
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
    shares_jobs_with=RARELY_READ,
)
