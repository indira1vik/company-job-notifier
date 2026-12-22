"""Lowe's technology jobs from talent.lowes.com (Phenom), read from the search data feed behind the page."""

from companies.platforms.phenom import phenom_company

COMPANY = phenom_company(
    slug="lowes",
    display_name="Lowe's",
    base_url="https://talent.lowes.com",
    ref_num="LOWEUS",
    country="United States of America",
    category="Technology",
    search_url="https://talent.lowes.com/us/en/c/technology-jobs",
)
