"""Parsing and reading rules of the adapters, on small copies of real responses."""

import asyncio
import json

import pytest

from core import config
from companies.parsers import meta as meta_parser
from core import runner
from companies import atlassian, bestbuy, bloomberg, citi, deloitte, homedepot, mongodb, nextiva, target, tmobile
from companies.platforms import radancy
from companies.platforms import json_api, pcsx, workday
from companies.registry import COMPANIES


@pytest.mark.parametrize("key", meta_parser.META_RESULT_KEYS)
def test_meta_reads_both_names_of_its_result_field(key):
    payload = json.dumps(
        {"data": {key: {"all_jobs": [{"id": "1", "title": "Software Engineer", "locations": ["Menlo Park, CA"]}]}}}
    )
    assert [job["key"] for job in meta_parser.parse_jobs(payload)] == ["1"]
    assert meta_parser.get_total_pages(payload) == 1


def test_atlassian_jobs_come_from_the_page_html():
    posting = {"id": "32", "title": "Engineer", "category": "Engineering"}
    entries = [
        {"fields": {**posting, "locations": ["Austin - United States -   Austin, Texas", "Remote - Remote"]}},
        {"fields": {**posting, "id": "33", "locations": ["London - United Kingdom"]}},
        {"fields": {**posting, "id": "34", "locations": None}},
    ]
    html = '<script>{"type":"careersGallery","parameters":{"data":{"type":"json","value":%s}}}</script>' % json.dumps(
        entries, separators=(",", ":")
    )
    jobs = atlassian.to_jobs(atlassian.extract_postings(html))
    assert [(job["key"], job["location"]) for job in jobs] == [("32", "Austin, United States")]
    with pytest.raises(RuntimeError):
        atlassian.extract_postings("<html>redesigned</html>")


def test_disney_results():
    html = """<section id="search-results" data-total-results="458"><ul id="search-results-jobs"><li class="">
      <a href="/en/job/burbank/iam-architect/391/104851550288" data-job-id="104851550288"><h2>IAM Architect</h2>
      <span class="job-brand">Corporate</span><span class="job-location">Burbank,  California</span></a>
      </li></ul></section>"""
    jobs, total = radancy.parse_results(html, "https://www.disneycareers.com/en")
    assert total == 458
    assert jobs[0]["key"] == "104851550288" and jobs[0]["location"] == "Burbank, California"
    assert jobs[0]["url"] == "https://www.disneycareers.com/en/job/burbank/iam-architect/391/104851550288"


def test_radancy_details_next_to_the_link():
    # Barclays puts the location and date beside the job link, not inside it.
    html = """<section id="search-results" data-total-results="80"><section id="search-results-list">
      <div class="list-item"><a class="job-title--link" data-job-id="98522053024"
        href="/job/whippany/executive-product-manager-vp/13015/98522053024"><strong>Executive Product Manager - VP</strong></a>
      <div class="job-location">Whippany, United States</div><div class="job-date"><span>17 Dec</span></div></div>
      </section></section>"""
    jobs, total = radancy.parse_results(html, "https://search.jobs.barclays")
    assert total == 80
    assert jobs[0]["title"] == "Executive Product Manager - VP"
    assert (jobs[0]["location"], jobs[0]["posted"]) == ("Whippany, United States", "17 Dec")
    assert jobs[0]["url"] == "https://search.jobs.barclays/job/whippany/executive-product-manager-vp/13015/98522053024"


class _Response:
    def __init__(self, status, headers=None):
        self.status, self.headers = status, headers or {}


def test_workday_gate_stops_after_a_refusal(monkeypatch):
    gate = workday.RequestGate()
    gate.MIN_INTERVAL_SECONDS = 0
    calls = []

    async def refuse():
        calls.append(1)
        return _Response(429, {"cf-mitigated": "challenge"})

    for _ in range(3):
        with pytest.raises(json_api.SiteRefused):
            asyncio.run(gate.send(refuse))
    assert len(calls) == 1


def test_only_cloudflare_workday_hosts_are_limited():
    limited = {slug for slug, company in COMPANIES.items() if company.limited_requests}
    assert {"nvidia", "cisco", "samsung", "cvs_wd", "workiva", "statestreet", "voya"} <= limited
    assert not limited & {"capitalone", "salesforce", "disney", "google"}


class _Page:
    async def wait_for_timeout(self, ms):
        pass


class _Browser:
    """Just enough of Playwright for collect_jobs."""

    async def new_context(self, **kwargs):
        return self

    async def new_page(self):
        return _Page()

    async def add_init_script(self, script):
        pass

    async def close(self):
        pass


def _read(monkeypatch, pages, known=None):
    async def scrape_page(page, runtime_config, url):
        result = pages[json_api.page_num_from_url(url) - 1]
        if isinstance(result, Exception):
            raise result
        return json_api.make_payload([{"key": key, "title": key} for key in result], 20 * len(pages))

    monkeypatch.setattr(runner, "scrape_page", scrape_page)
    jobs = asyncio.run(runner.collect_jobs(_Browser(), config.get_company_runtime("nvidia"), 200, known))
    return [job["key"] for job in jobs], runner.LAST_STATS["nvidia"]


def test_quick_read_stops_after_two_pages_of_saved_jobs(monkeypatch):
    pages = [["new", "a"], ["b"], ["late", "c"], ["d"], ["e"], ["never"]]
    keys, stats = _read(monkeypatch, pages, {"a", "b", "c", "d", "e"})
    assert keys == ["new", "a", "b", "late", "c", "d", "e"]
    assert not stats.complete and "nvidia" not in runner.LAST_ERRORS

    keys, stats = _read(monkeypatch, pages)
    assert keys[-1] == "never" and stats.complete


def test_a_refusal_keeps_the_pages_already_read(monkeypatch):
    keys, stats = _read(monkeypatch, [["a"], json_api.SiteRefused("no"), ["b"]])
    assert keys == ["a"] and stats.refused and not stats.complete


def test_greenhouse_board_filters_follow_the_board_page():
    import asyncio
    from companies.platforms.greenhouse import greenhouse_company

    offices = {"offices": [
        {"id": 1, "name": "USA", "child_ids": [2]},
        {"id": 2, "name": "Remote - AZ", "child_ids": []},
        {"id": 3, "name": "Canada", "child_ids": []},
    ]}
    departments = {"departments": [
        {"id": 10, "name": "Engineering", "child_ids": [11]},
        {"id": 11, "name": "Platform", "child_ids": []},
        {"id": 12, "name": "Sales", "child_ids": []},
    ]}

    def posting(job_id, office, department, category):
        return {
            "id": job_id, "title": f"Software Engineer {job_id}", "location": {"name": "Remote"},
            "first_published": "2026-12-20T10:00:00", "absolute_url": f"https://example.com/{job_id}",
            "offices": [{"id": office}], "departments": [{"id": department}],
            "metadata": [{"name": "Career Site Categories", "value": [category]}],
        }

    jobs = {"jobs": [
        posting(100, 2, 11, "Engineering & Technology"),  # US office below USA, sub-department: kept
        posting(101, 3, 11, "Engineering & Technology"),  # Canada: dropped
        posting(102, 2, 12, "Engineering & Technology"),  # Sales: dropped
        posting(103, 2, 11, "Retail"),                    # other category: dropped
    ]}

    class Response:
        def __init__(self, body):
            self.body, self.ok, self.status = body, True, 200

        async def json(self):
            return self.body

    class Request:
        async def get(self, url, timeout=None):
            if url.endswith("/offices"):
                return Response(offices)
            if url.endswith("/departments"):
                return Response(departments)
            assert "content=true" in url
            return Response(jobs)

    class Page:
        class context:
            request = Request()

    class Config:
        slug = "example"

    company = greenhouse_company(
        slug="example", display_name="Example", board="example",
        offices=(1,), departments=(10,), categories={"Career Site Categories": {"Engineering & Technology"}},
    )
    payload = json.loads(asyncio.run(company.fetch_page_html(Page(), Config(), "")))
    assert [job["job_id"] for job in payload["jobs"]] == ["100"]


def test_best_buy_results():
    fields = {
        "reqid": "3765356",
        "jobtitle": "Engineer, eCommerce &amp; Marketplace",
        "lastupdated": "18-Dec-2026",
        "formtext12": "Richfield",
        "formtext10": "Minnesota ",
    }
    job = {"Questions": [{"QuestionName": name, "Value": value} for name, value in fields.items()], "Link": "https://x/1"}
    assert bestbuy.parse_results({"Jobs": {"Job": [job]}}) == [
        {
            "key": "3765356",
            "job_id": "3765356",
            "title": "Engineer, eCommerce & Marketplace",
            "location": "Richfield, Minnesota",
            "posted": "2026-12-18",
            "url": "https://x/1",
        }
    ]


@pytest.mark.parametrize(
    "location",
    ["United States, California, San Diego", "San Diego, California, United States of America"],
)
def test_pcsx_locations_read_the_same_in_both_orders(location):
    assert pcsx._format_location(location) == "San Diego, California"


def test_bloomberg_results():
    html = """
    <div>1-12 of 49 results</div>
    <article class="article article--result"><h3><a href="https://bloomberg.avature.net/careers/JobDetail/ML-Engineer/46666">
      ML Engineer </a></h3><span class="list-item-location">New York, New York, United States of America</span></article>
    """
    jobs, total = bloomberg.parse_results(html)
    assert total == 49
    assert (jobs[0]["key"], jobs[0]["title"], jobs[0]["location"]) == ("46666", "ML Engineer", "New York, New York")


def test_target_results():
    document = {
        "requisitionid": "R1",
        "title": "Android Engineer",
        "city": "Brooklyn Park",
        "stateabbreviated": "MN",
        "dateposted": "2026-12-21T00:00:00Z",
        "url": "/jobs/w41/93/android-engineer",
    }
    job = target.parse_results({"results": [{"document": document}]})[0]
    assert (job["key"], job["location"], job["posted"]) == ("R1", "Brooklyn Park, MN", "2026-12-21")
    assert job["url"] == "https://corporate.target.com/jobs/w41/93/android-engineer"


def test_citi_keeps_us_jobs_only():
    def row(job_id, city, location):
        return (
            f'<li><h3><a class="sr-job-item__link" href="/job/{city}/developer/287/{job_id}" data-job-id="{job_id}">'
            f'Developer</a></h3><span class="sr-job-location">{location}</span></li>'
        )

    html = (
        '<input data-display="Jersey City, New Jersey, United States"><input data-display="Pune, Maharashtra, India">'
        '<section data-total-results="970">'
        + row(1, "tampa", "Tampa, Florida, United States")
        + row(2, "pune", "Pune, Maharashtra, India")
        + row(3, "jersey-city", "Multiple Locations")
        + row(4, "pune", "Multiple Locations")
        + "</section>"
    )
    jobs, total = citi.parse_page(html)
    assert total == 970
    assert [(job["key"], job["location"]) for job in jobs] == [("1", "Tampa, Florida"), ("3", "Jersey City; more")]


def test_tmobile_keeps_us_jobs_from_the_page_data():
    def job(ref, country):
        return {
            "requisitionID": ref,
            "title": "Software Engineer",
            "originalURL": f"software-engineer/job/{ref}",
            "locations": [{"countryAbbr": country, "cityStateAbbr": "Bellevue, WA"}],
        }

    state = {"jobSearch": {"totalJob": 27, "jobs": [job("REQ1", "US"), job("REQ2", "IN")]}}
    jobs, total = tmobile.parse_page(f"<script>window.__PRELOAD_STATE__ = {json.dumps(state)};</script>")
    assert total == 27
    assert [(j["key"], j["location"], j["url"]) for j in jobs] == [
        ("REQ1", "Bellevue, WA", "https://careers.t-mobile.com/software-engineer/job/REQ1")
    ]
    with pytest.raises(RuntimeError):
        tmobile.parse_page("<html></html>")


def test_homedepot_results():
    job = {
        "id": 24336347,
        "ref": "Req201409",
        "title": "Machine Learning Engineer II (Remote)",
        "primary_city": "Atlanta",
        "primary_state": "GA",
        "location_type": "Remote",
        "open_date": "2026-12-21T10:05:39",
        "url": "https://careers.homedepot.com/job/24336347/x/",
    }
    parsed = homedepot.parse_results({"searchResults": [{"job": job}]})[0]
    assert (parsed["key"], parsed["location"], parsed["posted"]) == ("24336347", "Atlanta, GA (Remote)", "2026-12-21")


@pytest.mark.parametrize(
    "location, expected",
    [("Palo Alto", True), ("Austin; Boston", True), ("Mexico City", False), ("Ontario; Toronto", False), ("Dublin, Ireland", False)],
)
def test_mongodb_us_cities(location, expected):
    assert mongodb.is_us(location) is expected


def test_deloitte_results():
    def card(job_id, location):
        return (
            f'<article class="article--result" data-total="353"><h3><a href="https://apply.deloitte.com/en_US/careers/JobDetail/'
            f'Data-Engineer/{job_id}"> Data Engineer </a></h3><div class="article__header__text__subtitle">'
            f"<span>Deloitte US</span> | <span>Deloitte Consulting LLP</span> | <span>{location}</span></div></article>"
        )

    html = card(1, "Hartford, Connecticut, United States") + card(2, "Multiple Locations") + card(3, "Pune, India")
    jobs, total = deloitte.parse_results(html)
    assert total == 353
    assert [(job["key"], job["location"]) for job in jobs] == [("1", "Hartford, Connecticut"), ("2", "Multiple Locations")]


@pytest.mark.parametrize("location, expected", [("New Mexico - Onsite", True), ("Mexico City, Mexico", False)])
def test_new_mexico_is_in_the_us(location, expected):
    assert json_api.is_us_location(location) is expected


@pytest.mark.parametrize(
    "location, expected",
    [("Scottsdale, Onsite", True), ("United States, Remote", True), ("Guadalajara, Onsite", False), ("Mexico, Remote", False)],
)
def test_nextiva_us_offices(location, expected):
    assert nextiva.is_us(location) is expected
