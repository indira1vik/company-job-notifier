"""Parsing and reading rules of the adapters, on small copies of real responses."""

import asyncio
import json

import pytest

from core import config
from companies.parsers import meta as meta_parser
from core import runner
from companies import atlassian, disney
from companies.platforms import json_api, workday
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
    jobs, total = disney.parse_results(html)
    assert total == 458
    assert jobs[0]["key"] == "104851550288" and jobs[0]["location"] == "Burbank, California"
    assert jobs[0]["url"] == "https://www.disneycareers.com/en/job/burbank/iam-architect/391/104851550288"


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
    assert {"nvidia", "cisco", "samsung", "cvs_wd"} <= limited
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
