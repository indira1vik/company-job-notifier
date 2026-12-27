"""End-to-end run behaviour with scraping and Telegram replaced by fakes."""

import asyncio
import json
from datetime import date, timedelta

import pytest

from core import config
from core import digest
import scraper
from core import workday_schedule
from core.health import load_health
from core.state import load_seen_jobs


@pytest.fixture
def fake_run(seen_dir, monkeypatch):
    """Returns run(listings) -> {company name: [titles sent]} for one scraper run."""
    listings: dict[str, list[dict]] = {}
    sent: dict[str, list[str]] = {}

    async def fake_collect(browser, runtime_config, pages, known_keys=None):
        return [dict(job) for job in listings.get(runtime_config.slug, [])]

    async def fake_send(groups, issues, now, on_delivered=None):
        for name, jobs in groups:
            sent.setdefault(name, []).extend(job["title"] for job in jobs)
            if on_delivered:
                on_delivered(name, jobs)
        return sum(len(jobs) for _, jobs in groups), True

    async def ok(*args, **kwargs):
        return True

    async def no_details(browser, jobs):
        return None

    class FakeBrowser:
        async def close(self):
            pass

    class FakePlaywright:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        @property
        def chromium(self):
            return self

        async def launch(self, **kwargs):
            return FakeBrowser()

    monkeypatch.setattr(scraper, "collect_jobs", fake_collect)
    monkeypatch.setattr(digest, "send_digest", fake_send)
    # Every run in these tests sends the digest: due from midnight, once per "day".
    monkeypatch.setattr(config, "DIGEST_HOURS", (0,))
    monkeypatch.setattr(scraper, "add_job_details", no_details)
    monkeypatch.setattr(scraper, "async_playwright", FakePlaywright)
    monkeypatch.setattr(scraper, "verify_bot", ok)

    def run(new_listings: dict[str, list[dict]]) -> dict[str, list[str]]:
        listings.clear()
        listings.update(new_listings)
        sent.clear()
        queue = digest.load_queue()
        queue["last_sent"] = ""
        digest._save_queue(queue)
        asyncio.run(scraper.run_scraper(list(new_listings)))
        return dict(sent)

    return run


def job(key, title="Software Engineer", days_ago=0):
    posted = (date.today() - timedelta(days=days_ago)).isoformat()
    return {"key": key, "title": f"{title} {key}", "url": f"https://x/{key}", "posted": posted}


def test_first_run_seeds_then_only_new_jobs_are_sent_once(fake_run):
    assert fake_run({"pinterest": [job("1"), job("2")]}) == {}
    assert sorted(load_seen_jobs("pinterest")) == ["1", "2"]

    sent = fake_run({"pinterest": [job("1"), job("2"), job("3")]})
    assert sent == {"Pinterest": ["Software Engineer 3"]}

    assert fake_run({"pinterest": [job("1"), job("2"), job("3")]}) == {}


def test_new_job_anywhere_in_the_listing_is_found(fake_run):
    fake_run({"amazon": [job(str(i)) for i in range(100)]})
    listing = [job(str(i)) for i in range(100)]
    listing.insert(73, job("new"))
    assert fake_run({"amazon": listing}) == {"Amazon": ["Software Engineer new"]}


def test_same_title_openings_are_all_sent(fake_run):
    fake_run({"capitalone": [job("0")]})
    sent = fake_run({"capitalone": [job("0"), job("a", "Backend Engineer"), job("b", "Backend Engineer")]})
    assert len(sent["Capital One"]) == 2


def test_old_and_filtered_jobs_are_saved_without_alerts(fake_run):
    fake_run({"google": [job("0")]})
    sent = fake_run(
        {"google": [job("0"), job("old", days_ago=45), job("pm", "Product Manager"), job("ok", days_ago=3)]}
    )
    assert sent == {"Google": ["Software Engineer ok"]}
    assert {"old", "pm", "ok"} <= set(load_seen_jobs("google"))


def test_flood_guard_saves_without_alerts(fake_run):
    fake_run({"nvidia": [job(str(i)) for i in range(60)]})
    sent = fake_run({"nvidia": [job(f"new-id-{i}") for i in range(60)]})
    assert sent == {}
    assert len(load_seen_jobs("nvidia")) == 120


def test_job_listed_by_both_cvs_adapters_is_sent_once(fake_run):
    fake_run({"cvs": [job("0")], "cvs_wd": [job("0")]})
    sent = fake_run({"cvs": [job("0"), job("R1")], "cvs_wd": [job("0"), job("R1")]})
    assert sum(len(titles) for titles in sent.values()) == 1


def test_a_stuck_company_does_not_block_the_others(fake_run, monkeypatch):
    fake_run({"pinterest": [job("0")], "reddit": [job("0")]})
    real_collect = scraper.collect_jobs

    async def slow_for_pinterest(browser, runtime_config, pages, known_keys=None):
        if runtime_config.slug == "pinterest":
            await asyncio.sleep(5)
        return await real_collect(browser, runtime_config, pages)

    monkeypatch.setattr(scraper, "collect_jobs", slow_for_pinterest)
    monkeypatch.setattr(scraper, "COMPANY_TIMEOUT_SECONDS", 0.2)
    with pytest.raises(SystemExit):  # a failed company makes the run exit non-zero
        fake_run({"pinterest": [job("0"), job("1")], "reddit": [job("0"), job("1")]})


def test_catch_up_with_many_new_jobs_is_not_mistaken_for_an_id_change(fake_run):
    fake_run({"apple": [job(str(i)) for i in range(40)]})
    listing = [job(str(i)) for i in range(40)] + [job(f"deep-{i}") for i in range(80)]
    sent = fake_run({"apple": listing})
    assert len(sent["Apple"]) == 80


def test_companies_run_one_at_a_time(fake_run, monkeypatch):
    running, most = 0, 0

    async def collect(browser, runtime_config, pages, known_keys=None):
        nonlocal running, most
        running += 1
        most = max(most, running)
        await asyncio.sleep(0.01)
        running -= 1
        return [job("0")]

    monkeypatch.setattr(scraper, "collect_jobs", collect)
    fake_run({"pinterest": [], "reddit": [], "stripe": []})
    assert most == 1


def test_a_partial_read_queues_its_jobs_but_counts_as_a_failure(fake_run, monkeypatch):
    fake_run({"amazon": [job("0")]})
    monkeypatch.setitem(scraper.LAST_ERRORS, "amazon", "Error on page 5: boom")
    with pytest.raises(SystemExit):
        fake_run({"amazon": [job("0"), job("1")]})
    assert "1" in load_seen_jobs("amazon")
    assert load_health()["amazon"]["consecutive_failures"] == 1


def test_a_refused_workday_company_waits_its_turn_without_counting_as_broken(fake_run, monkeypatch):
    fake_run({"nvidia": [job("0")], "hp": [job("0")]})
    monkeypatch.setitem(scraper.LAST_ERRORS, "nvidia", "Page 1: refused")
    monkeypatch.setitem(scraper.LAST_STATS, "nvidia", scraper.ReadStats(refused=True))
    fake_run({"nvidia": [], "hp": [job("0")]})
    assert load_health() == {}
    monkeypatch.setattr(workday_schedule, "MAX_WAIT", timedelta(0))
    with pytest.raises(SystemExit):
        fake_run({"nvidia": [], "hp": [job("0")]})
    assert "over 24 hours" in load_health()["nvidia"]["last_error"]


def test_limited_companies_take_turns_for_the_full_read(seen_dir, monkeypatch):
    clock = iter(range(1000))

    def record(slug, field):
        turns = workday_schedule._load()
        turns.setdefault(slug, {})[field] = f"2026-01-01T00:{next(clock):04d}"
        with open(workday_schedule._file(), "w") as handle:
            json.dump(turns, handle)

    monkeypatch.setattr(workday_schedule, "_record", record)
    full_reads = []
    for _ in range(3):
        reads = workday_schedule.plan(["nvidia", "pinterest", "hp", "cisco"])
        assert reads[1] == ("pinterest", True)  # not limited: keeps its place, always in full
        assert {slug for slug, in_full in reads[:4] if not in_full} == {"nvidia", "hp", "cisco"}
        full_reads.append(reads[4])
        workday_schedule.record_try(reads[4][0], full=True)
    assert sorted(full_reads) == [("cisco", True), ("hp", True), ("nvidia", True)]
    assert workday_schedule.plan(["pinterest", "stripe"]) == [("pinterest", True), ("stripe", True)]


def test_a_company_that_keeps_being_refused_does_not_block_the_others(fake_run, monkeypatch):
    """Only the first Workday request of each run is let through, and it is always refused."""
    tried = []
    clock = iter(range(1000))

    def record(slug, field):
        turns = workday_schedule._load()
        turns.setdefault(slug, {})[field] = f"2026-01-01T00:{next(clock):04d}"
        with open(workday_schedule._file(), "w") as handle:
            json.dump(turns, handle)

    async def refuse(browser, runtime_config, pages, known_keys=None):
        if not scraper.GATE.refused:
            tried.append(runtime_config.slug)
        scraper.GATE.refused = True
        scraper.LAST_STATS[runtime_config.slug] = scraper.ReadStats(refused=True)
        return []

    monkeypatch.setattr(workday_schedule, "_record", record)
    monkeypatch.setattr(workday_schedule, "waited_too_long", lambda slug: False)
    monkeypatch.setattr(scraper, "collect_jobs", refuse)
    for _ in range(6):
        monkeypatch.setattr(scraper.GATE, "refused", False)
        fake_run({"nvidia": [], "hp": [], "cisco": []})
    assert set(tried) == {"nvidia", "hp", "cisco"}


def test_waiting_clock_is_not_a_read(seen_dir):
    assert not workday_schedule.waited_too_long("nvidia")
    entry = workday_schedule._load()["nvidia"]
    assert "waiting_since" in entry and "last_read" not in entry
    entry["waiting_since"] = "2000-01-01T00:00:00+00:00"
    with open(workday_schedule._file(), "w", encoding="utf-8") as handle:
        json.dump({"nvidia": entry}, handle)
    assert workday_schedule.waited_too_long("nvidia")
    workday_schedule.record_read("nvidia")
    assert not workday_schedule.waited_too_long("nvidia")


@pytest.mark.parametrize("slug, opened", [("carvana", False), ("figma", True)])
def test_job_pages_on_a_blocked_site_are_not_opened(monkeypatch, slug, opened):
    calls = []

    async def record(browser, jobs):
        calls.append(jobs)

    monkeypatch.setattr(scraper, "add_job_details", record)
    monkeypatch.setattr(scraper, "queue_jobs", lambda *args: None)
    monkeypatch.setattr(scraper, "mark_jobs_seen", lambda *args: None)
    asyncio.run(scraper._queue_new_jobs(None, slug, [job("1")]))
    assert bool(calls) is opened


def test_jobs_needing_too_many_years_are_saved_without_alerts(fake_run, monkeypatch):
    async def read_years(browser, jobs):
        for item in jobs:
            item["years"] = {"five": "5+ yrs", "two": "2+ yrs"}.get(item["key"], "")

    fake_run({"google": [job("0")]})
    monkeypatch.setattr(scraper, "add_job_details", read_years)
    sent = fake_run({"google": [job("0"), job("five"), job("two"), job("unknown")]})
    assert sent == {"Google": ["Software Engineer two", "Software Engineer unknown"]}
    assert "five" in load_seen_jobs("google")  # so its page is not opened again next run


def test_a_job_on_both_the_simplify_list_and_its_own_site_is_sent_once(fake_run):
    fake_run({"nvidia": [job("JR0")], "simplify": [job("a")]})
    sent = fake_run({"simplify": [job("a"), job("JR1"), job("b")]})
    assert sent == {"Simplify new-grad list": ["Software Engineer JR1", "Software Engineer b"]}
    assert fake_run({"nvidia": [job("JR0"), job("JR1"), job("JR2")]}) == {"NVIDIA": ["Software Engineer JR2"]}
    assert fake_run({"simplify": [job("a"), job("JR1"), job("b"), job("JR2")]}) == {}
