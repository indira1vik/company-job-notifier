"""Microsoft careers (Eightfold PCSX): every job in the United States, remote ones included."""

from companies.platforms.pcsx import pcsx_company

COMPANY = pcsx_company(
    slug="microsoft",
    display_name="Microsoft",
    base_url="https://apply.careers.microsoft.com",
    domain="microsoft.com",
    filters=[("location", "United States"), ("filter_include_remote", "1")],
    search_url=(
        "https://apply.careers.microsoft.com/careers?start=0&location=United+States&pid=1970393557048446"
        "&sort_by=distance&filter_include_remote=1&filter_include_relocation=0"
    ),
)
