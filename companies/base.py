from dataclasses import dataclass
from typing import Awaitable, Callable

Job = dict[str, str]
PageMetricExtractor = Callable[[str], int | None]
ParseJobs = Callable[[str], list[Job]]
BuildSearchUrl = Callable[[str, int], str]
FetchPageHtml = Callable[..., Awaitable[str]]


@dataclass(frozen=True)
class CompanyDefinition:
    slug: str
    display_name: str
    default_search_url: str
    default_max_pages: int
    default_full_scrape_max_pages: int
    wait_selectors: tuple[str, ...]
    build_search_url: BuildSearchUrl
    parse_jobs: ParseJobs
    get_total_pages: PageMetricExtractor
    get_total_results: PageMetricExtractor
    fetch_page_html: FetchPageHtml | None = None
    full_scrape_posted_strategy: str = "source"
    regular_scrape_posted_strategy: str = "new-only-today"
    excluded_role_keywords: tuple[str, ...] = ()
    excluded_title_phrases: tuple[str, ...] = ()
    included_title_keywords: tuple[str, ...] = ()
    # Other adapters that list the same jobs under the same IDs (alert only once).
    shares_jobs_with: tuple[str, ...] = ()
    allow_empty_results: bool = False
    # Stop paginating at the first page with no jobs. Disable for adapters that
    # filter client-side, where one page can be empty while later pages match.
    stop_on_empty_page: bool = True
    # The adapter drops some of the site's jobs itself, so it keeps fewer than the site's total.
    filters_locally: bool = False
    # Result pages fetched at the same time after page 1. Only for adapters whose
    # fetch_page_html makes independent API requests (not page navigation).
    page_concurrency: int = 1
    # Results are sorted newest first, so a quick read can stop once it reaches pages
    # that hold only saved jobs (see core/workday_schedule.py).
    newest_first: bool = False
    # The host allows only a few requests per machine (Workday behind Cloudflare):
    # these companies take turns for a full read instead of all being read in full.
    limited_requests: bool = False
    # Open each new job's page for its pay, years and work type. Off when the jobs come from
    # an open feed but the job pages are on a site that blocks bots.
    reads_job_pages: bool = True
