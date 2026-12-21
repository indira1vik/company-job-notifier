from companies.platforms.greenhouse import greenhouse_company

COMPANY = greenhouse_company(
    slug="fanatics",
    display_name="Fanatics Collectibles",
    board="fanaticscollectibles",
    offices=(4018558009,),  # United States
    # field_5238646009 in the link: the board's "Career Site Categories" field.
    categories={
        "Career Site Categories": {
            "Data & Analytics",
            "Design, Creative & Social",
            "Engineering & Technology",
            "Strategy & Corporate Development",
        }
    },
    search_url=(
        "https://job-boards.greenhouse.io/fanaticscollectibles?offices%5B%5D=4018558009"
        "&field_5238646009%5B%5D=9656437009&field_5238646009%5B%5D=16951850009"
        "&field_5238646009%5B%5D=9656436009&field_5238646009%5B%5D=9656447009"
    ),
)
