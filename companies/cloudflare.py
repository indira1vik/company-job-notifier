from companies.platforms.greenhouse import greenhouse_company
from companies.platforms.json_api import is_us_location

# cloudflare.com/careers/jobs lists the jobs of this Greenhouse board. Its locations are work
# styles ("Hybrid", "Distributed"), so US is read from the office names ("Austin, TX", "Remote US").
COMPANY = greenhouse_company(
    slug="cloudflare",
    display_name="Cloudflare",
    board="cloudflare",
    us_office=is_us_location,
    location_from_offices=True,
    search_url="https://www.cloudflare.com/careers/jobs/?location=US",
)
