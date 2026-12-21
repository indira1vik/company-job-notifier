from companies.platforms.greenhouse import greenhouse_company

COMPANY = greenhouse_company(
    slug="twilio",
    display_name="Twilio",
    board="twilio",
    offices=(74918,),  # USA, with the offices under it
    search_url="https://job-boards.greenhouse.io/twilio?offices%5B%5D=74918",
)
