from companies.platforms.oracle_hcm import oracle_hcm_company

COMPANY = oracle_hcm_company(
    slug="ford",
    display_name="Ford",
    host="efds.fa.em5.oraclecloud.com",
    site_number="CX_1",
    # Country: United States
    location_id="300000000425727",
    posted_within_days=7,
    search_url=(
        "https://efds.fa.em5.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs"
        "?lastSelectedFacet=POSTING_DATES&location=United+States&locationId=300000000425727"
        "&locationLevel=country&mode=location&selectedLocationsFacet=300000000425727"
        "&selectedPostingDatesFacet=7"
    ),
)
