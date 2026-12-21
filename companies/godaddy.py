from companies.platforms.greenhouse import greenhouse_company

# careers.godaddy lists the jobs of this Greenhouse board; the bot keeps the US ones.
COMPANY = greenhouse_company(
    slug="godaddy",
    display_name="GoDaddy",
    board="godaddy",
    search_url="https://careers.godaddy/jobs/search?page=1&query=&country_codes%5B%5D=US",
)
