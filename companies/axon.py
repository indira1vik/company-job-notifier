from companies.platforms.greenhouse import greenhouse_company

# axon.com/careers lists the jobs of this Greenhouse board.
COMPANY = greenhouse_company(
    slug="axon",
    display_name="Axon",
    board="axon",
    categories={"Job Family Group": {"Data", "Engineering", "R&D", "Product", "Corporate IT"}},
    search_url=(
        "https://www.axon.com/careers/all"
        "?greenhouse-jobs-index%5BrefinementList%5D%5BjobFamilyGroup%5D%5B0%5D=Data"
        "&greenhouse-jobs-index%5BrefinementList%5D%5BjobFamilyGroup%5D%5B1%5D=Engineering"
        "&greenhouse-jobs-index%5BrefinementList%5D%5BjobFamilyGroup%5D%5B2%5D=R%26D"
        "&greenhouse-jobs-index%5BrefinementList%5D%5BjobFamilyGroup%5D%5B3%5D=Product"
        "&greenhouse-jobs-index%5BrefinementList%5D%5BjobFamilyGroup%5D%5B4%5D=Corporate%20IT"
    ),
)
