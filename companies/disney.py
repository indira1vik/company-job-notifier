"""Disney: www.disneycareers.com (Radancy TalentBrew) search results, filtered to the US.

Its Workday site, used before December 2026, now holds only a handful of jobs.
"""

from companies.platforms.radancy import radancy_company

COMPANY = radancy_company(
    slug="disney",
    display_name="Disney",
    site_url="https://www.disneycareers.com/en",
    # orgIds=391 is Disney's own job list. The bot adds Country: United States.
    search_url="https://www.disneycareers.com/en/search-jobs?k=&l=&orgIds=391",
)
