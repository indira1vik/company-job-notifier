"""Adapter for Greenhouse job boards via the public boards API (all jobs in one request)."""

from typing import Callable

from companies.platforms import json_api
from companies.base import CompanyDefinition
from core.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
)


def greenhouse_company(
    *,
    slug: str,
    display_name: str,
    board: str,
    us_office: Callable[[str], bool] | None = None,
    offices: tuple[int, ...] = (),
    departments: tuple[int, ...] = (),
    categories: dict[str, set[str]] | None = None,
    location_from_offices: bool = False,
    us_location: Callable[[str], bool] = json_api.is_us_location,
    search_url: str = "",
    reads_job_pages: bool = True,
) -> CompanyDefinition:
    """
    Build a company from a Greenhouse board token; keeps US jobs only.

    US is read from the location text, or from office names when us_office is
    given (for boards whose locations are bare city names). Office names need
    the full job payload (content=true). us_location: replaces the usual check of the
    location text, for boards that write bare city names there. search_url: the company's own careers page with
    the same jobs, to open in a browser (default: the Greenhouse board).

    The board page's own filters, as in its address:
    - offices: office IDs (`offices[]=`). A job is kept when it is in one of them or in an
      office under them, as on the board page; these offices replace the US check.
    - departments: department IDs (`departments[]=`), with their sub-departments.
    - categories: custom-field filters (`field_<id>[]=`), as {field name: allowed values}.
    location_from_offices: show the US office names as the location, for boards whose location
    is a work style ("Hybrid", "Distributed").
    reads_job_pages: see CompanyDefinition.
    """
    api_base = f"https://boards-api.greenhouse.io/v1/boards/{board}"
    api_url = f"{api_base}/jobs"
    if us_office or offices or departments or categories:
        api_url += "?content=true"
    board_url = f"https://job-boards.greenhouse.io/{board}"

    async def _with_children(page, kind: str, ids: tuple[int, ...]) -> set[int]:
        """The given office or department IDs plus every one under them."""
        response = await page.context.request.get(f"{api_base}/{kind}", timeout=30000)
        if not response.ok:
            raise RuntimeError(f"Greenhouse {kind} request failed with status {response.status}")
        tree = {node["id"]: node.get("child_ids") or [] for node in (await response.json()).get(kind) or []}
        missing = [node_id for node_id in ids if node_id not in tree]
        if missing:
            raise RuntimeError(f"Greenhouse board has no {kind} {missing}; the filter needs updating")
        found, stack = set(ids), list(ids)
        while stack:
            for child in tree.get(stack.pop(), []):
                if child not in found:
                    found.add(child)
                    stack.append(child)
        return found

    def _in_categories(posting: dict) -> bool:
        fields = {field.get("name"): field.get("value") for field in posting.get("metadata") or []}
        for name, allowed in (categories or {}).items():
            value = fields.get(name)
            values = value if isinstance(value, list) else [value]
            if not allowed & {str(item) for item in values if item}:
                return False
        return True

    async def fetch_page_html(page, runtime_config, url: str) -> str:
        print(f"[{runtime_config.slug}] Loading Greenhouse API: {api_url}")
        response = await page.context.request.get(api_url, timeout=30000)
        if not response.ok:
            raise RuntimeError(f"Greenhouse API request failed with status {response.status}")

        office_ids = await _with_children(page, "offices", offices) if offices else set()
        department_ids = await _with_children(page, "departments", departments) if departments else set()

        jobs = []
        for posting in (await response.json()).get("jobs") or []:
            location = ((posting.get("location") or {}).get("name") or "").strip()
            if department_ids and not department_ids & {item.get("id") for item in posting.get("departments") or []}:
                continue
            if categories and not _in_categories(posting):
                continue
            if office_ids:
                if not office_ids & {item.get("id") for item in posting.get("offices") or []}:
                    continue
            elif us_office:
                office_names = [office.get("name") or "" for office in posting.get("offices") or []]
                us_names = [name for name in office_names if us_office(name)]
                if not us_names:
                    continue
                if location_from_offices:
                    location = "; ".join(name.strip() for name in us_names)
            elif not us_location(location):
                continue
            job_id = str(posting.get("id") or "").strip()
            title = str(posting.get("title") or "").strip()
            if not job_id or not title:
                continue
            jobs.append(
                {
                    "key": job_id,
                    "job_id": job_id,
                    "title": title,
                    "location": json_api.format_locations(
                        location.replace(",", ";").split(";") if us_office and not location_from_offices else location.split(";")
                    ),
                    "posted": str(posting.get("first_published") or "").split("T", 1)[0],
                    "url": posting.get("absolute_url") or f"{board_url}/jobs/{job_id}",
                }
            )
        return json_api.make_payload(jobs, len(jobs))

    return CompanyDefinition(
        slug=slug,
        display_name=display_name,
        default_search_url=search_url or board_url,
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
        reads_job_pages=reads_job_pages,
    )
