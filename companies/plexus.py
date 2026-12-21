from companies.platforms.greenhouse import greenhouse_company

# plexusworldwide.com/careers lists the jobs of this Greenhouse board; the bot keeps the US ones.
COMPANY = greenhouse_company(
    slug="plexus",
    display_name="Plexus Worldwide",
    board="plexusworldwidellc",
    search_url="https://plexusworldwide.com/careers",
)
