# Company Jobs Notifier

Got bored checking careers page for major tech companies so I vibe coded a Job Notifier (Scrapes every hour).


A fully automated job-board monitor that scrapes career pages across 101 tech and finance companies and Simplify's new-grad job list, deduplicates listings against a persisted state store, and sends Telegram digests (9 AM, 3 PM, 6 PM and 9 PM) with every new opening. Runs on GitHub Actions, triggered every hour.

> **Operations guide:** current status, every company's configuration, filters, triggers and runbooks are in [docs/OPERATIONS.md](docs/OPERATIONS.md).

## Features

- **101 companies out of the box** — see the [list with links](#companies)
- **Simplify's new-grad list** — entry-level jobs from hundreds of other companies, read from [their public GitHub list](https://github.com/SimplifyJobs/New-Grad-Positions); companies the bot already reads are left out, except the ones Workday often blocks
- **Headless browser scraping** — Playwright + Chromium handles JS-heavy career pages and interactive pagination without brittle DOM hacks
- **Full-list comparison** — every run reads each company's complete US listing, one company at a time, and compares it with `seen_jobs/<slug>.json`, so a new job is found wherever the site puts it; new jobs are marked seen when queued and leave the digest queue only once delivered, so nothing repeats or is lost
- **Telegram digests** — new jobs are queued (`seen_jobs/_digest.json`) and sent at each of `DIGEST_HOURS` (9 AM, 3 PM, 6 PM, 9 PM), grouped by company, with the title linked to the posting plus location, post date, pay range, years of experience, remote/hybrid/onsite, team and job ID when the posting lists them (`core/details.py`; long runs are split into numbered parts)
- **Safe by default** — a company's first run saves its current jobs without alerts; jobs posted over 30 days ago are saved quietly; a flood guard catches sites that change their job IDs; a stuck site is stopped after 10 minutes; `tools/full_scrape.py` can seed state by hand
- **Title filtering** — your wanted titles are the lists at the top of `core/filters.py` (now: software engineers, any developer, SDE/SWE, full stack, frontend, backend, mobile/Android/iOS, forward deployed engineers, AI/ML roles, data engineers, IT and technical support, and new grad/junior/entry-level tech and data roles); senior and higher levels, managers, interns, sales and hardware roles are dropped (whole-word matching)
- **Experience filter** — jobs that need more than 2 years (`MAX_YEARS_EXPERIENCE` in `core/filters.py`) are skipped; jobs that do not say are kept
- **Scraper health in the digest** — a company that errors or returns 0 jobs for 3 runs in a row (`HEALTH_FAILURE_THRESHOLD`) is listed as "broken" in the next digest's issues section, and as "recovered" when it works again; state lives in `seen_jobs/_health.json`
- **Plug-in adapter architecture** — adding a new company is a single file that implements `CompanyDefinition`; no core code changes required
- **GitHub Actions CI/CD** — both workflows commit updated state back to the repo, cache the Playwright browser binary, and handle concurrent run conflicts with `git pull --rebase`

## Companies

Click a company to open the job search the bot reads. Your title rules (`core/filters.py`) are applied on top.

| # | Company | Filters in the link |
|---|---|---|
| 1 | [Accenture](https://www.accenture.com/us-en/careers/jobsearch?jt=Early%20Career) | US, Early Career |
| 2 | [Adobe](https://adobe.wd5.myworkdayjobs.com/en-US/external_experienced?locationCountry=bc33aa3152ec42d4995f4791a106ed09) | US jobs |
| 3 | [Affirm](https://job-boards.greenhouse.io/affirm) | None (the bot keeps US jobs) |
| 4 | [Airbnb](https://careers.airbnb.com/positions/?_where_you_work=united-states%2Csan-francisco-united-states%2Ccalifornia-united-states%2Ccalifornia-united-states-oregon-united-states-wash%2Cillinois-united-states%2Cnew-york-city-united-states&_jobs_sort=updated_at) | US places picked in the link (the bot keeps all US jobs) |
| 5 | [Amazon](https://atoz.amazon/en-us/jobs/search?sort=RECENT&filters=%5B%7B%22filterName%22%3A%22country%22%2C%22filterValues%22%3A%5B%22USA%22%5D%7D%2C%7B%22filterName%22%3A%22functionCategory%22%2C%22filterValues%22%3A%5B%22Corporate%22%5D%7D%5D) | US, Corporate category, newest first |
| 6 | [American Express](https://egug.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs?lastSelectedFacet=AttributeChar6&mode=location&selectedFlexFieldsFacets=%22AttributeChar6%7CTechnology%22&selectedLocationsFacet=300000000229164&selectedPostingDatesFacet=7) | US, Technology category, posted in the last 7 days |
| 7 | [Apple](https://jobs.apple.com/en-us/search?location=united-states-USA) | US jobs |
| 8 | [Atlassian](https://www.atlassian.com/company/careers/all-jobs) | None (the bot keeps US jobs) |
| 9 | [Autodesk](https://jobs.autodesk.com/careers?start=0&location=United+States&pid=1443155005085&sort_by=timestamp&filter_include_remote=1&filter_include_relocation=0&filter_job_category=technology%2Cdevelopment+engineering%2Cintern+fg%2Cartificial+intelligence%2Ctechnical+customer+support%2Cintern+fg%3B+development+engineering) | US, 6 tech categories, remote included |
| 10 | [Axon](https://www.axon.com/careers/all?greenhouse-jobs-index%5BrefinementList%5D%5BjobFamilyGroup%5D%5B0%5D=Data&greenhouse-jobs-index%5BrefinementList%5D%5BjobFamilyGroup%5D%5B1%5D=Engineering&greenhouse-jobs-index%5BrefinementList%5D%5BjobFamilyGroup%5D%5B2%5D=R%26D&greenhouse-jobs-index%5BrefinementList%5D%5BjobFamilyGroup%5D%5B3%5D=Product&greenhouse-jobs-index%5BrefinementList%5D%5BjobFamilyGroup%5D%5B4%5D=Corporate%20IT) | Data, Engineering, R&D, Product and Corporate IT (the bot keeps US jobs) |
| 11 | [Barclays](https://search.jobs.barclays/search-jobs?k=&l=United+States&orgIds=13015) | US jobs |
| 12 | [Best Buy](https://sjobs.brassring.com/TGnewUI/Search/Home/Home?partnerid=25632&siteid=5649#Job%20Category=&Job%20Level=&Employment%20Category=&Brand=&Job%20Search%20Categories=Digital%20and%20Technology&Location%20Number=&Auto%20req%20ID=&Language=&keyWordSearch=&locationSearch=) | Digital and Technology jobs |
| 13 | [Bloomberg](https://bloomberg.avature.net/careers/SearchJobs/?1845=%5B162537%2C162508%2C162552%2C162483%2C162484%2C162522%5D&1845_format=3996&2562=%5B219293%2C219290%2C219313%5D&2562_format=6594&listFilterMode=1&jobRecordsPerPage=12&) | US offices; technology, engineering and data |
| 14 | [ByteDance](https://joinbytedance.com/search?recruitment_id_list=201&job_category_id_list=&subject_id_list=&location_code_list=&keyword=&limit=12&offset=0) | Graduate jobs (the bot keeps US jobs) |
| 15 | [Capital One](https://capitalone.wd12.myworkdayjobs.com/en-US/Capital_One) | None (the bot keeps US jobs) |
| 16 | [CapitalG (portfolio)](https://careers.capitalg.com/jobs?locations=United+States&postedSince=P7D) | US, posted in the last 7 days (jobs at CapitalG's portfolio companies) |
| 17 | [Carvana](https://www.carvana.com/careers/jobs) | None (all jobs are in the US) |
| 18 | [Cerebras](https://jobs.ashbyhq.com/cerebras) | None (the bot keeps US jobs) |
| 19 | [Cisco](https://cisco.wd5.myworkdayjobs.com/en-US/Cisco_Careers) | None (the bot keeps US jobs) |
| 20 | [Citi](https://jobs.citi.com/category/technology-jobs/287/19627/1) | Technology category (the bot keeps US jobs) |
| 21 | [Cloudflare](https://www.cloudflare.com/careers/jobs/?location=US) | US jobs |
| 22 | [Coinbase](https://www.coinbase.com/careers/positions?location=remote+usa%2Cca%2Cny%2Cnc%2Ctx) | US (remote, CA, NY, NC, TX) |
| 23 | [Comcast](https://jobs.comcast.com/search-jobs?k=&l=United+States&orgIds=45483) | US jobs |
| 24 | [CVS Health](https://jobs.cvshealth.com/us/en/search-results?keywords=software) | Keyword "software" (the bot keeps US jobs) |
| 25 | [CVS Health (Workday)](https://cvshealth.wd1.myworkdayjobs.com/en-US/CVS_Health_Careers?jobFamilyGroup=e65dbadf6a50100168ed86fe4cf50001) | Technology category |
| 26 | [Databricks](https://www.databricks.com/company/careers/open-positions?department=all&location=United%20States) | US jobs |
| 27 | [Datadog](https://careers.datadoghq.com/all-jobs/?parent_department_Engineering%5B0%5D=Engineering&region_Americas%5B0%5D=Americas) | Engineering, Americas (the bot keeps US jobs) |
| 28 | [Dell](https://enterpriseplatform.dell.com/hcmUI/CandidateExperience/en/sites/careers/jobs?lastSelectedFacet=LOCATIONS&mode=location&selectedLocationsFacet=300000000471434) | US jobs |
| 29 | [Deloitte](https://apply.deloitte.com/en_US/careers/SearchJobs/?26444=%5B113185566%2C113185586%2C113185584%5D&26444_format=44221&listFilterMode=1&jobRecordsPerPage=10&sort=relevancy) | Technology and engineering areas (the bot keeps US jobs) |
| 30 | [Disney](https://www.disneycareers.com/en/search-jobs?k=&l=&orgIds=391) | None (the bot keeps US jobs) |
| 31 | [DoorDash](https://job-boards.greenhouse.io/doordashusa) | None (the bot keeps US jobs) |
| 32 | [Dropbox](https://www.dropbox.jobs/en/jobs/?search=&location=Remote+-+US%3A+All+locations&pagesize=20#results) | US (remote) |
| 33 | [Fanatics Collectibles](https://job-boards.greenhouse.io/fanaticscollectibles?offices%5B%5D=4018558009&field_5238646009%5B%5D=9656437009&field_5238646009%5B%5D=16951850009&field_5238646009%5B%5D=9656436009&field_5238646009%5B%5D=9656447009) | US; Data, Design, Engineering and Strategy categories |
| 34 | [Figma](https://www.figma.com/careers/#job-openings) | None (the bot keeps US jobs) |
| 35 | [Ford](https://efds.fa.em5.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs?lastSelectedFacet=POSTING_DATES&location=United+States&locationId=300000000425727&locationLevel=country&mode=location&selectedLocationsFacet=300000000425727&selectedPostingDatesFacet=7) | US, posted in the last 7 days |
| 36 | [GitLab](https://job-boards.greenhouse.io/gitlab?departments%5B%5D=4011044002) | Engineering department (the bot keeps US jobs) |
| 37 | [GoDaddy](https://careers.godaddy/jobs/search?page=1&query=&country_codes%5B%5D=US) | US jobs |
| 38 | [Goldman Sachs](https://higher.gs.com/results?LOCATION=AZ%7CAlbany%7CAtlanta%7CBoston%7CChicago%7CDeerfield%7CCincinnati%7CDallas%7CDraper%7CHouston%7CRichardson%7CJersey%20City%7CLos%20Angeles%7CNewport%20Beach%7CSan%20Francisco%7CMiami%7CTampa%7CWest%20Palm%20Beach%7CMinneapolis%7CNew%20York%7CPhiladelphia%7CSalt%20Lake%20City%7CWashington%7CWestport%7CWilmington&page=1&sort=POSTED_DATE) | US cities picked in the link, newest first |
| 39 | [Google](https://www.google.com/about/careers/applications/jobs/results/?location=United%20States&sort_by=date) | US, newest first |
| 40 | [Grafana Labs](https://job-boards.greenhouse.io/grafanalabs?offices%5B%5D=4087956004) | US (remote) |
| 41 | [Home Depot](https://careers.homedepot.com/job-search-results/?location=United%20States&country=US&radius=10&parent_category=Corporate&category%5B%5D=Technology) | US, corporate Technology jobs |
| 42 | [Honeycomb Insurance](https://job-boards.greenhouse.io/honeycombinsurance/?offices%5B%5D=4003948005) | US jobs |
| 43 | [HP](https://hp.wd5.myworkdayjobs.com/en-US/ExternalCareerSite?Location_Country=bc33aa3152ec42d4995f4791a106ed09) | US jobs |
| 44 | [Hudl](https://job-boards.greenhouse.io/hudl?offices%5B%5D=83416) | US jobs |
| 45 | [IBM](https://www.ibm.com/careers/search?field_keyword_05%5B0%5D=United%20States&sort=dcdate_desc) | US, newest first |
| 46 | [Intel](https://intel.wd1.myworkdayjobs.com/en-US/External) | None (the bot keeps US jobs) |
| 47 | [Intuit](https://jobs.intuit.com/search-jobs) | None (the bot keeps US jobs) |
| 48 | [Invesco](https://invesco.wd1.myworkdayjobs.com/en-US/IVZ?jobFamilyGroup=97a56ab3ad0b1018c668298bbb010001) | Technology jobs (the bot keeps US jobs) |
| 49 | [JPMorgan Chase](https://jpmc.fa.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1001/jobs?lastSelectedFacet=POSTING_DATES&location=United+States&locationId=300000000289738&locationLevel=country&mode=location&selectedPostingDatesFacet=7) | US, posted in the last 7 days |
| 50 | [Lowe's](https://talent.lowes.com/us/en/c/technology-jobs) | Technology category |
| 51 | [Lyft](https://app.careerpuck.com/job-board/lyft?locationId=l5xIqk1_) | US jobs |
| 52 | [Mary Kay](https://marykay.referrals.selectminds.com/et/Rk2qq3en/landingpages/information-services-amp-technology-opportunities-14) | IT jobs page |
| 53 | [Mastercard](https://careers.mastercard.com/us/en/search-results) | None (the bot keeps US jobs) |
| 54 | [Meta](https://www.metacareers.com/jobsearch/?sort_by_new=true&roles%5B0%5D=Full%20time%20employment&offices%5B0%5D=Irvine%2C%20CA&offices%5B1%5D=Newark%2C%20CA&offices%5B2%5D=Fremont%2C%20CA&offices%5B3%5D=Pasadena%2C%20CA&offices%5B4%5D=San%20Diego%2C%20CA&offices%5B5%5D=San%20Mateo%2C%20CA&offices%5B6%5D=Sausalito%2C%20CA&offices%5B7%5D=Menlo%20Park%2C%20CA&offices%5B8%5D=Sunnyvale%2C%20CA&offices%5B9%5D=Cambridge%2C%20MA&offices%5B10%5D=Foster%20City%2C%20CA&offices%5B11%5D=Los%20Angeles%2C%20CA&offices%5B12%5D=Santa%20Clara%2C%20CA&offices%5B13%5D=Mountain%20View%2C%20CA&offices%5B14%5D=San%20Francisco%2C%20CA&offices%5B15%5D=Northridge%2C%20CA&offices%5B16%5D=Boston%2C%20MA&offices%5B17%5D=Redmond%2C%20WA&offices%5B18%5D=Seattle%2C%20WA&offices%5B19%5D=Bellevue%2C%20WA&offices%5B20%5D=New%20York%2C%20NY&offices%5B21%5D=Austin%2C%20TX&offices%5B22%5D=Temple%2C%20TX&offices%5B23%5D=El%20Paso%2C%20TX&offices%5B24%5D=Garland%2C%20TX&offices%5B25%5D=Houston%2C%20TX&offices%5B26%5D=Fort%20Worth%2C%20TX&offices%5B27%5D=Chicago%2C%20IL&offices%5B28%5D=Miami%2C%20Florida&offices%5B29%5D=Mesa%2C%20AZ&offices%5B30%5D=Chandler%2C%20AZ&offices%5B31%5D=Atlanta%2C%20GA&offices%5B32%5D=North%20America) | Full-time, US offices, newest first |
| 55 | [Microsoft](https://apply.careers.microsoft.com/careers?start=0&location=United+States&pid=1970393557048446&sort_by=distance&filter_include_remote=1&filter_include_relocation=0) | US, including remote |
| 56 | [MongoDB](https://www.mongodb.com/company/careers/see-jobs) | None (the bot keeps US jobs) |
| 57 | [Mozilla](https://job-boards.greenhouse.io/mozilla?offices%5B%5D=77552) | US (remote) |
| 58 | [Netflix](https://explore.jobs.netflix.net/careers?pid=790320175578&Region=ucan&domain=netflix.com&sort_by=new) | US and Canada, newest first |
| 59 | [Nextiva](https://www.nextiva.com/company/careers#open-positions) | None (the bot keeps US jobs) |
| 60 | [Notion](https://www.notion.com/careers) | None (the bot keeps US jobs) |
| 61 | [NVIDIA](https://nvidia.wd5.myworkdayjobs.com/en-US/NVIDIAExternalCareerSite?locationHierarchy1=2fcb99c455831013ea52fb338f2932d8) | US jobs |
| 62 | [onsemi](https://hctz.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1001/jobs?lastSelectedFacet=POSTING_DATES&mode=location&selectedLocationsFacet=300000000345520&selectedPostingDatesFacet=7) | US, posted in the last 7 days |
| 63 | [OpenAI](https://openai.com/careers/search/?l=d9ccdc8b-a098-476b-8d89-e8609e0d963d%2C07ed9191-5bc6-421b-9883-f1ac2e276ad7%2Cbbd9f7fe-aae5-476a-9108-f25aea8f6cd2%2C16c48b76-8036-4fe3-a18f-e9d357395713%2Ce8062547-b090-4206-8f1e-7329e0014e98) | 5 locations (the bot keeps all US jobs) |
| 64 | [Oracle](https://eeho.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_45001/jobs?lastSelectedFacet=POSTING_DATES&mode=location&selectedLocationsFacet=300000000149325&selectedPostingDatesFacet=7) | US, posted in the last 7 days |
| 65 | [Palo Alto Networks](https://paloaltonetworks.wd5.myworkdayjobs.com/en-US/panwexternalcareers) | None (the bot keeps US jobs) |
| 66 | [Paramount](https://careers.paramount.com/search/?q=&sortColumn=referencedate&sortDirection=desc) | Newest first (the bot keeps US jobs) |
| 67 | [PayPal](https://paypal.eightfold.ai/careers?domain=paypal.com&start=0&location=United+States&pid=274923927529&sort_by=distance&filter_include_remote=1&filter_include_relocation=0) | US, including remote |
| 68 | [Pinterest](https://job-boards.greenhouse.io/pinterest) | None (the bot keeps US jobs) |
| 69 | [Plaid](https://plaid.com/careers/) | None (the bot keeps US jobs) |
| 70 | [Plexus Worldwide](https://plexusworldwide.com/careers) | None (the bot keeps US jobs) |
| 71 | [Qualcomm](https://careers.qualcomm.com/careers?start=0&location=United+States&pid=446721201019&sort_by=distance&filter_include_remote=0&filter_include_relocation=0) | US jobs |
| 72 | [Ramp](https://ramp.com/careers/#jobs) | None (the bot keeps US jobs) |
| 73 | [Red Hat](https://redhat.wd5.myworkdayjobs.com/en-US/jobs?a=bc33aa3152ec42d4995f4791a106ed09) | US jobs |
| 74 | [Reddit](https://job-boards.greenhouse.io/reddit) | None (the bot keeps US jobs) |
| 75 | [Robinhood](https://careers.robinhood.com/) | None (the bot keeps US jobs) |
| 76 | [Roblox](https://careers.roblox.com/jobs?disciplines=engineering) | Engineering, plus Early Career (the bot keeps US jobs) |
| 77 | [Salesforce](https://salesforce.wd12.myworkdayjobs.com/en-US/external_career_site?CF_-_REC_-_LRV_-_Job_Posting_Anchor_-_Country_from_Job_Posting_Location_Extended=bc33aa3152ec42d4995f4791a106ed09&timeType=0e28126347c3100fe3b402cf26290000&workerSubType=3a910852b2c31010f48d2bbc8b020000) | US, full-time, regular employees |
| 78 | [Samsara](https://www.samsara.com/company/careers/roles) | None (the bot keeps US jobs) |
| 79 | [Samsung](https://sec.wd3.myworkdayjobs.com/en-US/Samsung_Careers?Location_Country=bc33aa3152ec42d4995f4791a106ed09&jobFamilyGroup=189767dd6c9201e189e3eaa6db299dc7) | US, Software category |
| 80 | [SeekOut](https://www.seekout.com/company/careers/roles/) | None (the bot keeps US jobs) |
| 81 | [SmartRent](https://smartrent.com/careers/apply/) | None (the bot keeps US jobs) |
| 82 | [Snowflake](https://jobs.ashbyhq.com/snowflake) | None (the bot keeps US jobs) |
| 83 | [Spotify](https://jobs.lever.co/spotify) | None (the bot keeps US jobs) |
| 84 | [Starbucks](https://apply.starbucks.com/careers?start=0&location=United+States&pid=481080822567&sort_by=distance&filter_include_remote=1&filter_include_relocation=0&filter_job_category=technology) | US, Technology category, including remote |
| 85 | [State Street](https://statestreet.wd1.myworkdayjobs.com/en-US/Global?Location_Country=bc33aa3152ec42d4995f4791a106ed09&jobFamilyGroup=56250981e7cb01b9a0c0c6893041490c) | US, Technology category |
| 86 | [Stripe](https://stripe.com/careers/search?locations=North+America--United+States) | US jobs |
| 87 | [T-Mobile](https://careers.t-mobile.com/?filter%5Bcategory%5D%5B0%5D=Technology&filter%5Bcategory%5D%5B1%5D=Information%20Technology&sort_by=update_date) | Technology and Information Technology categories |
| 88 | [Tailscale](https://job-boards.greenhouse.io/tailscale/?offices%5B%5D=4008466005) | US (remote) |
| 89 | [Target](https://corporate.target.com/careers/job-search?currentPage=1&jobCategories=Corporate&country=United%20States) | US, Corporate jobs |
| 90 | [Terzo](https://job-boards.greenhouse.io/terzo) | None (the bot keeps US jobs) |
| 91 | [Twilio](https://job-boards.greenhouse.io/twilio?offices%5B%5D=74918) | US jobs |
| 92 | [Uber](https://jobs.uber.com/en/jobs/?countries=United+States) | US jobs |
| 93 | [Verizon](https://verizon.wd12.myworkdayjobs.com/en-US/verizon-careers?jobFamilyGroup=4466d54cbeba1000ae7ce217cd6d0001&jobFamilyGroup=4466d54cbeba1000ae7ce480184d0000) | Technology and Campus jobs (the bot keeps US jobs) |
| 94 | [Verkada](https://www.verkada.com/careers/) | None (the bot keeps US jobs) |
| 95 | [Visa](https://visa.wd5.myworkdayjobs.com/en-US/Visa?locationCountry=bc33aa3152ec42d4995f4791a106ed09&jobFamilyGroup=e8c806498390105c6260a580252a0363&jobFamilyGroup=d48eccdc23121000b8a44df0bd370000) | US, Engineering & Technology and Data Science categories |
| 96 | [Voya Financial](https://godirect.wd5.myworkdayjobs.com/en-US/voya_jobs?jobFamilyGroup=501d456ddb5410d2886ad131b5b65c27) | One job category (the bot keeps US jobs) |
| 97 | [Whitepages](https://recruiting.paylocity.com/recruiting/jobs/All/e3c2cebf-3823-40f0-8b38-b57243d71f11/WHITEPAGES-INC) | None (the bot keeps US jobs) |
| 98 | [Workday](https://workday.wd5.myworkdayjobs.com/en-US/Workday?Location_Country=bc33aa3152ec42d4995f4791a106ed09) | US jobs |
| 99 | [Workiva](https://workiva.wd503.myworkdayjobs.com/en-US/careers) | None (the bot keeps US jobs) |
| 100 | [Yahoo](https://ouryahoo.wd5.myworkdayjobs.com/en-US/careers?Location_Country=bc33aa3152ec42d4995f4791a106ed09) | US jobs |
| 101 | [Zscaler](https://job-boards.greenhouse.io/zscaler) | None (the bot keeps US jobs) |

Plus [Simplify's new-grad list](https://github.com/SimplifyJobs/New-Grad-Positions) (`companies/simplify.py`).

To change a search, set the filters on the company's site and update its file in `companies/`.
Technical details for each company are in [docs/OPERATIONS.md](docs/OPERATIONS.md#companies-101).

## How It Works

```text
cron-job.org → workflow_dispatch (every hour)
  │
  └─► python scraper.py --company <slugs>
        │
        ├─ Launch headless Chromium via Playwright
        ├─ For each company adapter (one at a time, up to 10 min each):
        │   ├─ Fetch its FULL US listing (Workday behind Cloudflare: newest pages, full reads in turns)
        │   ├─ Parse & normalise job records  ──► { title, team, location, posted, url, job_id }
        │   ├─ Compare with seen_jobs/<slug>.json → jobs not seen before
        │   ├─ Apply title / US / age filters
        │   ├─ Open each new job's page for pay, experience, work type (core/details.py)
        │   └─ Add new jobs to the digest queue (seen_jobs/_digest.json)
        ├─ First run to finish at/after 9 AM, 3 PM, 6 PM, 9 PM: send the digest  ──► 📬 Telegram
        └─ Commit updated seen_jobs/ back to repo (push retried)
```

## Setup

### Prerequisites

- Python 3.12+
- A [Telegram bot token and chat ID](https://core.telegram.org/bots#how-do-i-create-a-bot)

### Local

```bash
git clone https://github.com/<you>/faang-jobs-notifier.git
cd faang-jobs-notifier

python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium

cp .env.example .env   # fill in TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID
```

### GitHub Actions

1. Fork / push to your own repository.
2. Add two repository secrets: `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
3. Nothing to seed: each company's first run saves its current jobs without alerts.
4. Point an external scheduler (this fork uses cron-job.org) at the `scrape.yml` `workflow_dispatch` endpoint every hour. GitHub's own `schedule:` trigger fired too rarely to rely on. See [docs/OPERATIONS.md](docs/OPERATIONS.md#external-trigger-cron-joborg).

## Usage

```bash
# Scrape all companies (uses DEFAULT_COMPANIES from config)
python scraper.py

# Scrape specific companies
python scraper.py --company apple --company google
python scraper.py --company apple,google,meta   # comma-separated also works

# Check that jobs are extracted properly (reads live sites, changes nothing)
python tools/check_companies.py
python tools/check_companies.py --company meta --show 5

# Seed seen_jobs/ by hand without sending alerts (optional; first runs do this automatically)
python tools/full_scrape.py
python tools/full_scrape.py --company amazon,uber

# Check the live bot end to end: schedule, runs, companies, links, titles, digest, Telegram
python tools/check_bot.py
```

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `TELEGRAM_BOT_TOKEN` | Yes | — | Bot token from @BotFather |
| `TELEGRAM_CHAT_ID` | Yes | — | Target chat / channel ID |
| `PAGE_LOAD_TIMEOUT` | No | `30000` | Playwright page load timeout (ms) |
| `JOB_CARD_TIMEOUT` | No | `8000` | Selector wait timeout (ms) |
| `MAX_SEEN_JOBS` | No | `7500` | Saved jobs per company; above it, the oldest ones no longer listed are dropped |
| `COMPANIES` | No | `apple` | Comma-separated slugs (the workflows pass all 101 and `simplify`) |
| `ALERT_TIMEZONE` | No | `America/Phoenix` | Time zone for the digest hour |
| `DIGEST_HOURS` | No | `9,15,18,21` | Hours (0–23, comma-separated) after which a digest is sent |
| `HEALTH_FAILURE_THRESHOLD` | No | `3` | Consecutive failures before a company is listed as broken in the digest |

## Adding a New Company

1. Create `companies/<slug>.py` defining `COMPANY`, usually with a shared builder (`workday_company`, `greenhouse_company`, `oracle_hcm_company`, `ashby_company`, `lever_company`, `eightfold_company`).
2. Register it in `companies/registry.py`.
3. Set its page limit (`default_full_scrape_max_pages`) above the site's page count.
4. Add the slug to the company lists in `scrape.yml` and `full-scrape.yml` and push. Its first run saves current jobs without alerts.

Full checklist: [docs/OPERATIONS.md](docs/OPERATIONS.md#add-a-company).

## Project Structure

```
company-job-notifier/
├── scraper.py            # Start here: one run (read every company, queue new jobs, send the digest)
├── core/                 # The engine
│   ├── filters.py        #   Which job titles you get (edit the lists at the top)
│   ├── config.py         #   Settings and environment variables
│   ├── runner.py         #   Opens pages and walks through a company's list
│   ├── state.py          #   Saved jobs (seen_jobs/) and title matching
│   ├── digest.py         #   Digest queue and when to send it
│   ├── notifier.py       #   Telegram messages
│   ├── details.py        #   Pay, experience and work type from job pages
│   ├── health.py         #   Broken / recovered companies
│   └── workday_schedule.py # Turns between Workday companies
├── companies/            # One file per company, plus:
│   ├── registry.py       #   The list of companies
│   ├── base.py           #   What a company file defines
│   ├── platforms/        #   Shared readers: Workday, Greenhouse, Lever, Ashby, Eightfold, Oracle, JSON APIs
│   └── parsers/          #   HTML parsers for sites read as web pages
├── tools/                # Run by hand
│   ├── check_bot.py      #   End-to-end check of the live bot
│   ├── check_companies.py #  Compares extracted jobs with what each live site reports
│   ├── filter_audit.py   #   Lists saved jobs each filter rule drops
│   ├── full_scrape.py    #   Seed seen_jobs/ without alerts
│   └── send_recent.py    #   Re-send jobs posted on a given day
├── tests/                # pytest suite
├── seen_jobs/            # Saved state, committed by the bot after every run
├── docs/OPERATIONS.md    # Status, configuration and runbooks
└── .github/workflows/    # scrape.yml (hourly), full-scrape.yml, send-recent.yml, tests.yml
```

## Tech Stack

- **[Playwright](https://playwright.dev/python/)** — browser automation
- **[Beautiful Soup 4](https://www.crummy.com/software/BeautifulSoup/)** — HTML parsing
- **[httpx](https://www.python-httpx.org/)** — async HTTP for API-based adapters and Telegram
- **[python-dotenv](https://pypi.org/project/python-dotenv/)** — local env management
- **GitHub Actions** — scheduling and state commit-back
