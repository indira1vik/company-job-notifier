from companies.platforms.oracle_hcm import oracle_hcm_company

COMPANY = oracle_hcm_company(
    slug="jpmc",
    display_name="JPMorgan Chase",
    host="jpmc.fa.oraclecloud.com",
    site_number="CX_1001",
    # Country: United States
    location_id="300000000289738",
    posted_within_days=7,
    search_url=(
        "https://jpmc.fa.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1001/jobs"
        "?lastSelectedFacet=POSTING_DATES&location=United+States&locationId=300000000289738"
        "&locationLevel=country&mode=location&selectedPostingDatesFacet=7"
    ),
)
