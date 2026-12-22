from companies.platforms.oracle_hcm import oracle_hcm_company

COMPANY = oracle_hcm_company(
    slug="onsemi",
    display_name="onsemi",
    host="hctz.fa.us2.oraclecloud.com",
    site_number="CX_1001",
    # Country: United States
    location_id="300000000345520",
    posted_within_days=7,
    search_url=(
        "https://hctz.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1001/jobs"
        "?lastSelectedFacet=POSTING_DATES&mode=location&selectedLocationsFacet=300000000345520"
        "&selectedPostingDatesFacet=7"
    ),
)
