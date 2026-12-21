"""Mastercard jobs from careers.mastercard.com (Phenom), read from the search data feed behind the page."""

from companies.platforms.phenom import phenom_company

COMPANY = phenom_company(
    slug="mastercard",
    display_name="Mastercard",
    base_url="https://careers.mastercard.com",
    ref_num="MASRUS",
    # The link has no filters; the bot keeps the United States jobs.
    country="United States of America",
    search_url="https://careers.mastercard.com/us/en/search-results",
)
