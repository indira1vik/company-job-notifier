from companies.platforms.greenhouse import greenhouse_company

# dropbox.jobs lists the jobs of this Greenhouse board ("Remote - US: All locations", ...).
COMPANY = greenhouse_company(
    slug="dropbox",
    display_name="Dropbox",
    board="dropbox",
    us_office=lambda name: name == "US",
    search_url="https://www.dropbox.jobs/en/jobs/?search=&location=Remote+-+US%3A+All+locations&pagesize=20#results",
)
