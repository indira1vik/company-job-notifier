from companies.platforms.greenhouse import greenhouse_company
from companies.platforms.json_api import is_us_location

# The board writes bare city names ("Palo Alto", "Austin; Boston"), and its office names often
# don't match the job's location, so US cities are recognised by name.
US_CITIES = frozenset(
    "Atlanta|Austin|Baltimore|Boca Raton|Boston|Boulder|Charlotte|Chicago|Cincinnati|Cleveland|Columbus|"
    "Conshohocken|Dallas|Denver|Detroit|Hartford|Houston|Indianapolis|Jacksonville|Kansas City|Key West|"
    "Las Vegas|Los Angeles|Miami|Milwaukee|Minneapolis|Nashville|New York City|Orlando|Palo Alto|Philadelphia|"
    "Phoenix|Pittsburgh|Portland|Princeton|Providence|Raleigh|Royal Oak|Sacramento|Salt Lake City|San Antonio|"
    "San Diego|San Francisco|San Jose|Seattle|St. Louis|Tampa|Tampa Bay|Tysons".split("|")
)


def is_us(location: str) -> bool:
    return is_us_location(location) or any(part.strip() in US_CITIES for part in location.split(";"))


# mongodb.com/company/careers/see-jobs lists the jobs of this Greenhouse board.
COMPANY = greenhouse_company(
    slug="mongodb",
    display_name="MongoDB",
    board="mongodb",
    us_location=is_us,
    search_url="https://www.mongodb.com/company/careers/see-jobs",
)
