"""Qualcomm careers (Eightfold PCSX): every job in the United States."""

from companies.platforms.pcsx import pcsx_company

COMPANY = pcsx_company(
    slug="qualcomm",
    display_name="Qualcomm",
    base_url="https://careers.qualcomm.com",
    domain="qualcomm.com",
    filters=[("location", "United States")],
    search_url=(
        "https://careers.qualcomm.com/careers?start=0&location=United+States&pid=446721201019"
        "&sort_by=distance&filter_include_remote=0&filter_include_relocation=0"
    ),
)
