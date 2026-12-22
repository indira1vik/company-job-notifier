from companies.platforms.greenhouse import greenhouse_company

# smartrent.com/careers/apply lists the jobs of this Greenhouse board.
COMPANY = greenhouse_company(
    slug="smartrent",
    display_name="SmartRent",
    board="smartrent",
    search_url="https://smartrent.com/careers/apply/",
)
