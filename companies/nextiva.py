from companies.platforms.greenhouse import greenhouse_company
from companies.platforms.json_api import is_us_location


def is_us(location: str) -> bool:
    # Its US offices are written without a state: "Scottsdale, Onsite", "Dallas, Hybrid".
    return is_us_location(location) or any(city in location for city in ("Scottsdale", "Phoenix", "Dallas"))


# nextiva.com/company/careers lists the jobs of this Greenhouse board.
COMPANY = greenhouse_company(
    slug="nextiva",
    display_name="Nextiva",
    board="nextiva",
    us_location=is_us,
    search_url="https://www.nextiva.com/company/careers#open-positions",
)
