from companies.platforms.greenhouse import greenhouse_company

# databricks.com/company/careers lists the jobs of this Greenhouse board; the bot keeps the US ones.
COMPANY = greenhouse_company(
    slug="databricks",
    display_name="Databricks",
    board="databricks",
    search_url="https://www.databricks.com/company/careers/open-positions?department=all&location=United%20States",
)
