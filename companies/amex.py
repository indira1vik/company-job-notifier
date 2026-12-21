from companies.platforms.oracle_hcm import oracle_hcm_company

COMPANY = oracle_hcm_company(
    slug="amex",
    display_name="American Express",
    host="egug.fa.us2.oraclecloud.com",
    site_number="CX_1",
    # Country: United States
    location_id="300000000229164",
    posted_within_days=7,
    # Job group: Technology
    flex_fields=("AttributeChar6|Technology",),
    search_url=(
        "https://egug.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs"
        "?lastSelectedFacet=AttributeChar6&mode=location"
        "&selectedFlexFieldsFacets=%22AttributeChar6%7CTechnology%22"
        "&selectedLocationsFacet=300000000229164&selectedPostingDatesFacet=7"
    ),
)
