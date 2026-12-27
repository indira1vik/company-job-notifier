"""Years of experience: read from the posting's text, and used to skip jobs that need too many."""

import asyncio

import pytest

from core import details, filters
from core.details import extract_years, needs_too_many_years

YEARS = [
    # Plain requirements, in the wordings the sites use.
    ("5+ years of full-stack software development experience", "5+ yrs"),
    ("BS and a minimum of 3 years relevant industry experience.", "3+ yrs"),
    ("Minimum of five years of professional experience in machine learning", "5+ yrs"),
    ("5 or more years in embedded, automotive or robotics.", "5+ yrs"),
    ("Five (5) years of experience in software development", "5+ yrs"),
    ("3+ years in software engineering with a front end focus", "3+ yrs"),
    ("5+ years\u2019 experience developing 3D rendering software", "5+ yrs"),
    ("Relevant Work Experience\n5-7 Years\nSimilar Jobs", "5\u20137 yrs"),
    ("2-4+ years Technical engineering experience. (Required)", "2\u20134 yrs"),
    ("0-2 years of experience", "0\u20132 yrs"),
    ("1 year of experience with SQL", "1+ yrs"),
    # Several requirements: all are needed, so the highest counts.
    ("Required Qualifications\n7+ years in software engineering, including 2+ years in GenAI application development", "7+ yrs"),
    ("1+ years of testing experience\n3+ years of non-internship professional front end, web or mobile software "
     "development using JavaScript, HTML and CSS experience", "3+ yrs"),
    # Alternatives: the lowest is enough.
    ("12+ years of programming experience in a relevant language OR 8+ years experience with a PhD", "8+ yrs"),
    ("Master's degree in Computer Science and one year of research or work experience in the job offered. "
     "Alternatively, a Bachelor's degree and five years of progressive experience.", "1+ yrs"),
    ("Bachelor's degree and 5 years of experience.\nEmployer will accept a Master's degree and 2 years of experience.", "2+ yrs"),
    # Oracle: experience in months, and a separate "Years" field.
    ("Employer will accept a Master's degree and 48 months of experience in the job offered", "4+ yrs"),
    ("6 months of experience with Git", ""),
    ("Years\n3 to 5+ years\nAdditional Info\nMinimum of 1 year of experience as a CCL Developer.", "3\u20135 yrs"),
    # Preferred years are shown but are not a requirement.
    ("Basic Qualifications\n2+ years of experience in Java\nPreferred Qualifications\n6+ years of experience in C++", "2+ yrs"),
    ("Preferred qualifications:\n3+ years of relevant experience", "3+ yrs preferred"),
    ("5+ years of experience preferred", "5+ yrs preferred"),
    ("Basic Qualifications: 2+ years of experience. Preferred Qualifications: 5+ years of experience.", "2+ yrs"),
    ("Preferred qualifications\nCloud\nMinimum qualifications\n4 years of experience in Java", "4+ yrs"),
    # A degree or years: the degree is enough.
    ("Degree in Statistics, or at least 4+ years of relevant experience", ""),
    # Not experience at all.
    ("At least 18 years of age. Work experience is welcome.", ""),
    ("Must be 18 years or older with some experience", ""),
    ("6 hours per pay period for the first five years of employment, for all experience levels", ""),
    ("Goldman Sachs' over 150 years of expertise and experience", ""),
    ("Our company has 20 years of experience in banking", ""),
    ("Background check upon hire and every two years thereafter for all experience levels", ""),
    ("AIML residency is a one-year program", ""),
    ("No numbers here", ""),
]


@pytest.mark.parametrize("text, expected", YEARS)
def test_years_of_experience(text, expected):
    assert extract_years(text) == expected


def test_years_in_other_listed_jobs_are_ignored():
    posting = "2+ years of experience in Java\n" + "About the team.\n" * 100
    assert extract_years(posting + "Similar jobs\n10+ years of experience leading teams") == "2+ yrs"


@pytest.mark.parametrize("years", ["3+ yrs", "5+ yrs", "12+ yrs", "3\u20135 yrs"])
def test_jobs_needing_more_than_two_years_are_skipped(years):
    assert needs_too_many_years({"years": years})


@pytest.mark.parametrize("years", ["", "0\u20132 yrs", "1+ yrs", "2+ yrs", "2\u20134 yrs", "5+ yrs preferred"])
def test_jobs_needing_two_years_or_less_or_unknown_are_kept(years):
    assert not needs_too_many_years({"years": years})


def test_a_job_whose_page_was_never_read_is_kept():
    assert not needs_too_many_years({"title": "Software Engineer"})


def test_the_limit_can_be_changed_or_turned_off(monkeypatch):
    monkeypatch.setattr(filters, "MAX_YEARS_EXPERIENCE", 5)
    assert not needs_too_many_years({"years": "5+ yrs"})
    monkeypatch.setattr(filters, "MAX_YEARS_EXPERIENCE", None)
    assert not needs_too_many_years({"years": "12+ yrs"})


class SlowPage:
    """A job page whose text appears after a few reads."""

    def __init__(self, texts):
        self.texts = texts

    async def goto(self, *args, **kwargs):
        pass

    async def wait_for_load_state(self, *args, **kwargs):
        pass

    async def inner_text(self, *args, **kwargs):
        return self.texts.pop(0) if len(self.texts) > 1 else self.texts[0]

    async def close(self):
        pass


@pytest.mark.parametrize("texts, expected", [(["", "Loading", "x" * 5000], "x" * 5000), (["short posting"], "short posting")])
def test_a_page_that_loads_slowly_is_waited_for(monkeypatch, texts, expected):
    class Context:
        async def new_page(self):
            return SlowPage(list(texts))

    async def no_wait(seconds):
        pass

    monkeypatch.setattr(details.asyncio, "sleep", no_wait)
    assert asyncio.run(details._page_text(Context(), "https://x")) == expected


def test_pages_of_sites_that_refuse_bots_are_not_opened(monkeypatch):
    opened = []

    async def record(context, url):
        opened.append(url)
        return "2+ years of experience"

    class Browser:
        async def new_context(self, **kwargs):
            return self

        async def close(self):
            pass

    monkeypatch.setattr(details, "_page_text", record)
    urls = ["https://www.tesla.com/careers/1", "https://jobs.fidelity.com/2", "https://notesla.com/3"]
    asyncio.run(details.add_job_details(Browser(), [{"url": url} for url in urls]))
    assert opened == ["https://notesla.com/3"]
