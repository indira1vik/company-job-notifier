"""Verizon: Technology and Campus & Apprenticeships jobs in the United States.

mycareer.verizon.com asks visitors to prove they are not a bot, so the bot reads Verizon's
Workday site, where the same jobs are open to everyone.
"""

from companies.platforms.workday import is_us_posting, workday_company

COMPANY = workday_company(
    slug="verizon",
    display_name="Verizon",
    host="verizon.wd12.myworkdayjobs.com",
    tenant="verizon",
    site="verizon-careers",
    applied_facets={
        "jobFamilyGroup": [
            "4466d54cbeba1000ae7ce217cd6d0001",  # Technology
            "4466d54cbeba1000ae7ce480184d0000",  # Campus & Apprenticeships
        ],
    },
    # The site has no country filter; keep US postings.
    posting_filter=is_us_posting,
)
