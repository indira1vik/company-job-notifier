from companies.platforms.greenhouse import greenhouse_company

COMPANY = greenhouse_company(
    slug="hudl",
    display_name="Hudl",
    board="hudl",
    offices=(83416,),  # USA - All Locations, with every office under it
    search_url="https://job-boards.greenhouse.io/hudl?offices%5B%5D=83416",
)
