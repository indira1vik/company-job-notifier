from companies.platforms.greenhouse import greenhouse_company

# carvana.com has a bot check, so this reads Carvana's public Greenhouse feed and never opens
# the job pages (they are on carvana.com). Every job is in the US, some without a state.
COMPANY = greenhouse_company(
    slug="carvana",
    display_name="Carvana",
    board="carvana",
    us_location=lambda location: True,
    search_url="https://www.carvana.com/careers/jobs",
    reads_job_pages=False,
)
