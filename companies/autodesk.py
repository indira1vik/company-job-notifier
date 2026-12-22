"""Autodesk careers (Eightfold PCSX): six tech categories in the United States, remote ones included."""

from companies.platforms.pcsx import pcsx_company

CATEGORIES = (
    "technology",
    "development engineering",
    "intern fg",
    "artificial intelligence",
    "technical customer support",
    "intern fg; development engineering",
)

COMPANY = pcsx_company(
    slug="autodesk",
    display_name="Autodesk",
    base_url="https://jobs.autodesk.com",
    domain="autodesk.com",
    filters=[
        ("location", "United States"),
        ("filter_include_remote", "1"),
        *(("filter_job_category", category) for category in CATEGORIES),
    ],
    search_url=(
        "https://jobs.autodesk.com/careers?start=0&location=United+States&pid=1443155005085&sort_by=timestamp"
        "&filter_include_remote=1&filter_include_relocation=0&filter_job_category=technology"
        "%2Cdevelopment+engineering%2Cintern+fg%2Cartificial+intelligence%2Ctechnical+customer+support"
        "%2Cintern+fg%3B+development+engineering"
    ),
)
