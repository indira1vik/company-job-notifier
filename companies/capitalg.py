"""CapitalG portfolio job board (careers.capitalg.com, run on Consider): US jobs at CapitalG's
portfolio companies, posted in the last 7 days.

The board's search API needs the page's session and its security token (x-csrf-token), so the
board is opened once, the token is taken from the page's own search request, and the whole
list is read from inside the page (100 jobs a request, following the API's cursor).
"""

import json

from companies.platforms import json_api
from companies.base import CompanyDefinition
from core.filters import (
    EXCLUDED_LEVEL_KEYWORDS,
    DEFAULT_EXCLUDED_TITLE_PHRASES,
    WANTED_TITLE_KEYWORDS,
)

BOARD_URL = "https://careers.capitalg.com"
SEARCH_URL = f"{BOARD_URL}/jobs?locations=United+States&postedSince=P7D"
# The same filters as SEARCH_URL: locations=United States, postedSince=P7D (7 days).
QUERY = {"locations": ["United States"], "postedSince": "P7D", "promoteFeatured": False}
PAGE_SIZE = 100
MAX_REQUESTS = 50

_FETCH_JS = """async ([token, body]) => {
  const r = await fetch('/api-boards/search-jobs', {method: 'POST', body: JSON.stringify(body),
    headers: {'content-type': 'application/json', accept: 'application/json', 'x-csrf-token': token}});
  return [r.status, await r.text()];
}"""


async def fetch_page_html(page, runtime_config, url: str) -> str:
    print(f"[{runtime_config.slug}] Loading the job board")
    tokens = []
    page.on("request", lambda request: tokens.append(request.headers.get("x-csrf-token")) if "search-jobs" in request.url else None)
    await page.goto(SEARCH_URL, wait_until="domcontentloaded", timeout=45000)
    for _ in range(20):
        if any(tokens):
            break
        await page.wait_for_timeout(500)
    token = next((t for t in tokens if t), None)
    if not token:
        raise RuntimeError("CapitalG board did not make its search request; the page has probably changed")

    jobs, total, sequence = [], None, None
    for _ in range(MAX_REQUESTS):
        meta = {"size": PAGE_SIZE, **({"sequence": sequence} if sequence else {})}
        body = {"meta": meta, "board": {"id": "capitalg", "isParent": True}, "query": QUERY}
        status, text = await page.evaluate(_FETCH_JS, [token, body])
        if status != 200:
            raise RuntimeError(f"CapitalG search request failed with status {status}")
        data = json.loads(text)
        total = data.get("total", total)
        for job in data.get("jobs") or []:
            job_id = str(job.get("jobId") or "").strip()
            title = " ".join(str(job.get("title") or "").split())
            if not job_id or not title:
                continue
            # Job IDs come from each company's own job system, so they are only unique per company.
            key = f"{job.get('companySlug') or job.get('companyName')}:{job_id}"
            jobs.append(
                {
                    "key": key,
                    "job_id": job_id,
                    "title": title,
                    "team": job.get("companyName") or "",
                    "location": json_api.format_locations(job.get("locations") or []),
                    "posted": str(job.get("timeStamp") or "")[:10],
                    "url": job.get("url") or job.get("applyUrl") or SEARCH_URL,
                }
            )
        sequence = (data.get("meta") or {}).get("sequence")
        if not sequence or not data.get("jobs"):
            break
    return json_api.make_payload(jobs, total)


COMPANY = CompanyDefinition(
    slug="capitalg",
    display_name="CapitalG (portfolio)",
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
)
