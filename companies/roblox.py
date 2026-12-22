from companies.platforms.greenhouse import greenhouse_company

# careers.roblox.com lists the jobs of this Greenhouse board. Its new-grad and intern jobs are in
# a department of their own, so that one is read next to Engineering.
COMPANY = greenhouse_company(
    slug="roblox",
    display_name="Roblox",
    board="roblox",
    departments=(66439, 70434),  # Engineering, Early Career (each with its teams)
    search_url="https://careers.roblox.com/jobs?disciplines=engineering",
)
