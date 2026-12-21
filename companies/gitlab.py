from companies.platforms.greenhouse import greenhouse_company

COMPANY = greenhouse_company(
    slug="gitlab",
    display_name="GitLab",
    board="gitlab",
    departments=(4011044002,),  # Engineering, with its sub-departments
    search_url="https://job-boards.greenhouse.io/gitlab?departments%5B%5D=4011044002",
)
