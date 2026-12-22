from companies.platforms.ashby import ashby_company

# openai.com blocks bots, so this reads OpenAI's public Ashby feed. The link picks 5 locations;
# the bot keeps every US job instead.
COMPANY = ashby_company(
    slug="openai",
    display_name="OpenAI",
    board="openai",
    search_url=(
        "https://openai.com/careers/search/?l=d9ccdc8b-a098-476b-8d89-e8609e0d963d"
        "%2C07ed9191-5bc6-421b-9883-f1ac2e276ad7%2Cbbd9f7fe-aae5-476a-9108-f25aea8f6cd2"
        "%2C16c48b76-8036-4fe3-a18f-e9d357395713%2Ce8062547-b090-4206-8f1e-7329e0014e98"
    ),
)
