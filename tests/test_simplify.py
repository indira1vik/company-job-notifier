"""Simplify's new-grad list: many companies in one file, without repeating the bot's own."""

import pytest

from companies import simplify
from companies.registry import COMPANIES


def listing(**changes):
    return {
        "id": "uuid-1",
        "company_name": "OpenBots",
        "title": "Junior AI Engineer",
        "url": "https://openbots.example/jobs/1?utm_source=Simplify",
        "locations": ["Sunrise, FL"],
        "active": True,
        "is_visible": True,
        "date_posted": 1798329600,  # 2026-12-27 00:00 UTC
        **changes,
    }


def test_a_listing_becomes_a_job_with_its_company():
    assert simplify.to_jobs([listing()]) == [
        {
            "key": "uuid-1",
            "title": "Junior AI Engineer",
            "company": "OpenBots",
            "location": "Sunrise, FL",
            "posted": "2026-12-27",
            "url": "https://openbots.example/jobs/1?utm_source=Simplify",
        }
    ]


@pytest.mark.parametrize(
    "changes",
    [
        {"active": False},
        {"is_visible": False},
        {"locations": ["London, UK"]},
        {"locations": ["Remote in Canada", "Toronto, ON, Canada"]},
        {"locations": []},
        {"company_name": "Google"},
        {"company_name": "JP Morgan Chase"},
        {"company_name": "The Walt Disney Company"},
        {"company_name": "Dell Technologies"},
        {"company_name": "CVS Health"},
    ],
)
def test_closed_foreign_and_already_covered_listings_are_dropped(changes):
    assert simplify.to_jobs([listing(**changes)]) == []


@pytest.mark.parametrize("location", ["NYC", "SF", "LA", "South SF", "Remote in USA", "United States"])
def test_short_us_locations_are_kept(location):
    assert len(simplify.to_jobs([listing(locations=["London, UK", location])])) == 1


@pytest.mark.parametrize(
    "company, url, key",
    [
        ("NVIDIA", "https://nvidia.wd5.myworkdayjobs.com/Site/job/US-CA/Software-Engineer_JR2031573", "JR2031573"),
        ("Visa", "https://visa.wd5.myworkdayjobs.com/Portal/job/US-TX/Software-Engineer_REF082600W-2", "REF082600W"),
        ("Workday", "https://workday.wd5.myworkdayjobs.com/Workday/job/USA/Engineer_JR-0108524?ref=Simplify", "JR-0108524"),
        ("Cisco", "https://careers.cisco.com/global/en/job/2030715", "2030715"),
    ],
)
def test_companies_the_bot_can_rarely_read_are_kept_under_their_own_job_id(company, url, key):
    assert [job["key"] for job in simplify.to_jobs([listing(company_name=company, url=url)])] == [key]


def test_the_list_and_the_rarely_read_companies_share_their_saved_ids():
    assert {"nvidia", "adobe", "intel", "visa"} <= set(COMPANIES["simplify"].shares_jobs_with)
    assert "simplify" in COMPANIES["nvidia"].shares_jobs_with
    assert "simplify" not in COMPANIES["google"].shares_jobs_with


def test_every_rarely_read_company_is_filled_in():
    limited = {slug for slug, company in COMPANIES.items() if company.limited_requests}
    assert set(simplify.RARELY_READ) == limited - {"cvs_wd"}  # CVS is also read from its main site
