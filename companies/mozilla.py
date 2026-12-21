from companies.platforms.greenhouse import greenhouse_company

COMPANY = greenhouse_company(
    slug="mozilla",
    display_name="Mozilla",
    board="mozilla",
    offices=(77552,),  # Remote US
    search_url="https://job-boards.greenhouse.io/mozilla?offices%5B%5D=77552",
)
