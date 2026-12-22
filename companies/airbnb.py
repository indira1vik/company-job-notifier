from companies.platforms.greenhouse import greenhouse_company
from companies.platforms.json_api import is_us_location


def is_us(location: str) -> bool:
    # A few jobs only say "San Francisco" or "Miami, San Francisco".
    return is_us_location(location) or "San Francisco" in location


# careers.airbnb.com lists the jobs of this Greenhouse board. The link picks some US places;
# the bot keeps every US job.
COMPANY = greenhouse_company(
    slug="airbnb",
    display_name="Airbnb",
    board="airbnb",
    us_location=is_us,
    search_url=(
        "https://careers.airbnb.com/positions/?_where_you_work=united-states%2Csan-francisco-united-states"
        "%2Ccalifornia-united-states%2Ccalifornia-united-states-oregon-united-states-wash"
        "%2Cillinois-united-states%2Cnew-york-city-united-states&_jobs_sort=updated_at"
    ),
)
