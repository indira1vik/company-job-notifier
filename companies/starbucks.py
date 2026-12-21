"""Starbucks careers (Eightfold PCSX): Technology jobs in the United States, remote ones included."""

from companies.platforms.pcsx import pcsx_company

COMPANY = pcsx_company(
    slug="starbucks",
    display_name="Starbucks",
    base_url="https://apply.starbucks.com",
    domain="starbucks.com",
    filters=[
        ("location", "United States"),
        ("filter_include_remote", "1"),
        ("filter_job_category", "technology"),
    ],
    search_url=(
        "https://apply.starbucks.com/careers?start=0&location=United+States&pid=481080822567"
        "&sort_by=distance&filter_include_remote=1&filter_include_relocation=0&filter_job_category=technology"
    ),
)
