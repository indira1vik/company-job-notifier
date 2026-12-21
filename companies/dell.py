from companies.platforms.oracle_hcm import oracle_hcm_company

COMPANY = oracle_hcm_company(
    slug="dell",
    display_name="Dell",
    host="enterpriseplatform.dell.com",
    site_number="careers",
    # Country: United States
    location_id="300000000471434",
    search_url=(
        "https://enterpriseplatform.dell.com/hcmUI/CandidateExperience/en/sites/careers/jobs"
        "?lastSelectedFacet=LOCATIONS&mode=location&selectedLocationsFacet=300000000471434"
    ),
)
