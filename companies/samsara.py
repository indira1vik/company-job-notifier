from companies.platforms.greenhouse import greenhouse_company

# samsara.com/company/careers/roles lists the jobs of this Greenhouse board. Its locations
# ("Remote - AZ") don't always say the country, so the "USA" office group is used instead.
COMPANY = greenhouse_company(
    slug="samsara",
    display_name="Samsara",
    board="samsara",
    offices=(82089,),  # USA, with every US office under it
    search_url="https://www.samsara.com/company/careers/roles",
)
