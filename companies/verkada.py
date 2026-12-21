from companies.platforms.greenhouse import greenhouse_company

# verkada.com/careers lists the jobs of this Greenhouse board; the bot keeps the US ones.
COMPANY = greenhouse_company(
    slug="verkada",
    display_name="Verkada",
    board="verkada",
    search_url="https://www.verkada.com/careers/",
)
