from companies.platforms.greenhouse import greenhouse_company

# careers.datadoghq.com lists the jobs of this Greenhouse board.
COMPANY = greenhouse_company(
    slug="datadog",
    display_name="Datadog",
    board="datadog",
    departments=(9022,),  # Engineering, with its teams (interns, product, design, security, ...)
    search_url=(
        "https://careers.datadoghq.com/all-jobs/?parent_department_Engineering%5B0%5D=Engineering"
        "&region_Americas%5B0%5D=Americas"
    ),
)
