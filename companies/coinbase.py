from companies.platforms.greenhouse import greenhouse_company

# coinbase.com/careers lists the jobs of this Greenhouse board; the bot keeps the US ones
# ("Remote - USA", "Hybrid - New York, NY", "Charlotte, NC", ...).
COMPANY = greenhouse_company(
    slug="coinbase",
    display_name="Coinbase",
    board="coinbase",
    search_url="https://www.coinbase.com/careers/positions?location=remote+usa%2Cca%2Cny%2Cnc%2Ctx",
)
