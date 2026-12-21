"""PayPal careers (Eightfold PCSX at paypal.eightfold.ai): every job in the United States.

Replaced PayPal's Workday site in December 2026, which refused most automated requests.
"""

from companies.platforms.pcsx import pcsx_company

COMPANY = pcsx_company(
    slug="paypal",
    display_name="PayPal",
    base_url="https://paypal.eightfold.ai",
    domain="paypal.com",
    filters=[("location", "United States"), ("filter_include_remote", "1")],
    search_url=(
        "https://paypal.eightfold.ai/careers?domain=paypal.com&start=0&location=United+States"
        "&pid=274923927529&sort_by=distance&filter_include_remote=1&filter_include_relocation=0"
    ),
)
