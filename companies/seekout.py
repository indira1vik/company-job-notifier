from companies.platforms.greenhouse import greenhouse_company

# seekout.com/company/careers lists the jobs of this Greenhouse board; the bot keeps the US ones.
COMPANY = greenhouse_company(
    slug="seekout",
    display_name="SeekOut",
    board="seekout",
    search_url="https://www.seekout.com/company/careers/roles/",
)
