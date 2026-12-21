from companies.platforms.greenhouse import greenhouse_company

# stripe.com/careers lists the jobs of this Greenhouse board; the bot keeps the US ones.
COMPANY = greenhouse_company(
    slug="stripe",
    display_name="Stripe",
    board="stripe",
    # Locations are bare city names; offices are "US", "US-SF-HQ", "US-Remote", ...
    us_office=lambda name: name == "US" or name.startswith("US-"),
    search_url="https://stripe.com/careers/search?locations=North+America--United+States",
)
