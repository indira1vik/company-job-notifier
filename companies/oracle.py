from companies.platforms.oracle_hcm import oracle_hcm_company

COMPANY = oracle_hcm_company(
    slug="oracle",
    display_name="Oracle",
    host="eeho.fa.us2.oraclecloud.com",
    site_number="CX_45001",
    # Country: United States
    location_id="300000000149325",
    posted_within_days=7,
    search_url=(
        "https://eeho.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_45001/jobs"
        "?lastSelectedFacet=POSTING_DATES&mode=location&selectedLocationsFacet=300000000149325"
        "&selectedPostingDatesFacet=7"
    ),
)
