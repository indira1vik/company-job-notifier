# Company Jobs Notifier

Got bored checking careers page for major tech companies so I vibe coded a Job Notifier (Scrapes every hour).


A fully automated job-board monitor that scrapes career pages across 72 tech and finance companies, deduplicates listings against a persisted state store, and sends Telegram digests (9 AM, 3 PM, 6 PM and 9 PM) with every new opening. Runs on GitHub Actions, triggered every hour.

> **Operations guide:** current status, every company's configuration, filters, triggers and runbooks are in [docs/OPERATIONS.md](docs/OPERATIONS.md).

## Features

- **72 companies out of the box** — Accenture, Adobe, Affirm, Amazon, American Express, Apple, Atlassian, Barclays, ByteDance, CapitalG (portfolio board), Capital One, Cerebras, Cisco, Cloudflare, Coinbase, Comcast, CVS Health (two adapters), Databricks, Dell, Disney, DoorDash, Dropbox, Fanatics Collectibles, Ford, GitLab, GoDaddy, Goldman Sachs, Google, Grafana Labs, Honeycomb Insurance, HP, Hudl, IBM, Intel, Intuit, JPMorgan Chase, Lyft, Mary Kay, Mastercard, Meta, Microsoft, Mozilla, Netflix, NVIDIA, Oracle, Palo Alto Networks, Paramount, PayPal, Pinterest, Plexus Worldwide, Red Hat, Reddit, Salesforce, Samsara, Samsung, SeekOut, Snowflake, Spotify, Starbucks, State Street, Stripe, Tailscale, Terzo, Twilio, Uber, Verkada, Voya Financial, Whitepages, Workiva, Yahoo, and Zscaler
- **Headless browser scraping** — Playwright + Chromium handles JS-heavy career pages and interactive pagination without brittle DOM hacks
- **Full-list comparison** — every run reads each company's complete US listing, one company at a time, and compares it with `seen_jobs/<slug>.json`, so a new job is found wherever the site puts it; new jobs are marked seen when queued and leave the digest queue only once delivered, so nothing repeats or is lost
- **Telegram digests** — new jobs are queued (`seen_jobs/_digest.json`) and sent at each of `DIGEST_HOURS` (9 AM, 3 PM, 6 PM, 9 PM), grouped by company, with the title linked to the posting plus location, post date, pay range, years of experience, remote/hybrid/onsite, team and job ID when the posting lists them (`core/details.py`; long runs are split into numbered parts)
- **Safe by default** — a company's first run saves its current jobs without alerts; jobs posted over 30 days ago are saved quietly; a flood guard catches sites that change their job IDs; a stuck site is stopped after 10 minutes; `tools/full_scrape.py` can seed state by hand
- **Title filtering** — your wanted titles are the lists at the top of `core/filters.py` (now: software engineer/developer, SDE/SWE, full stack, frontend, backend, mobile/Android/iOS, forward deployed engineers, AI/ML roles, IT and technical support, and new grad/junior/entry-level tech and data roles); senior and higher levels, managers, interns, sales and hardware roles are dropped (whole-word matching)
- **Scraper health in the digest** — a company that errors or returns 0 jobs for 3 runs in a row (`HEALTH_FAILURE_THRESHOLD`) is listed as "broken" in the next digest's issues section, and as "recovered" when it works again; state lives in `seen_jobs/_health.json`
- **Plug-in adapter architecture** — adding a new company is a single file that implements `CompanyDefinition`; no core code changes required
- **GitHub Actions CI/CD** — both workflows commit updated state back to the repo, cache the Playwright browser binary, and handle concurrent run conflicts with `git pull --rebase`

## Supported Companies

| Source | Companies |
|--------|-----------|
| Workday jobs API (`companies/platforms/workday.py`) | Adobe, Capital One, Cisco, CVS (Workday), HP, Intel, NVIDIA, Palo Alto Networks, Red Hat, Salesforce, Samsung, State Street, Voya Financial, Workiva, Yahoo |
| Greenhouse boards API (`companies/platforms/greenhouse.py`) | Affirm, Cloudflare, Coinbase, Databricks, DoorDash, Dropbox, Fanatics Collectibles, GitLab, GoDaddy, Grafana Labs, Honeycomb Insurance, Hudl, Mozilla, Pinterest, Plexus Worldwide, Reddit, Samsara, SeekOut, Stripe, Tailscale, Terzo, Twilio, Verkada, Zscaler |
| Oracle Recruiting Cloud API (`companies/platforms/oracle_hcm.py`) | American Express, Dell, Ford, JPMorgan Chase, Oracle |
| Eightfold career sites (`companies/platforms/pcsx.py`, `eightfold.py`) | Microsoft, PayPal, Starbucks / Netflix |
| Radancy career sites (`companies/platforms/radancy.py`) | Barclays, Comcast, Disney |
| Phenom career sites (`companies/platforms/phenom.py`) | CVS Health, Mastercard |
| Ashby / Lever / Paylocity | Cerebras, Snowflake / Spotify / Whitepages |
| Company-specific | Accenture (job search feed), Amazon (`search.json`), Apple (embedded JSON), Atlassian (JSON in its careers page), ByteDance (job API), CapitalG portfolio board (Consider API), Goldman Sachs, Google (`AF_initDataCallback`), IBM (search API), Intuit (Radancy results), Lyft (CareerPuck API), Mary Kay (SelectMinds page), Meta (GraphQL), Paramount (SuccessFactors HTML), Uber (in-page API fetch) |

Per-company pages, site-side filters and notes are in [docs/OPERATIONS.md](docs/OPERATIONS.md#companies-72).

## Company Search URLs

Each company file (`companies/<name>.py`) holds the search the bot runs on that company's careers site.
Open the URL in a browser to see the same list the bot reads. The bot reads the **whole** list every run,
so the sort order never decides which jobs are found. Your title rules (`core/filters.py`) are then
applied to every job in the list.

To change a company's search: change the filters on its careers site, copy the new address from the
browser, and put it in the company file. The notes below say what each part of the address does.
Some sites are read through a data feed (API) behind the page rather than the page itself. For those,
the filters are set in the code next to the URL.

### Amazon: US, Corporate jobs
`https://atoz.amazon/en-us/jobs/search?sort=RECENT&filters=%5B%7B%22filterName%22%3A%22country%22%2C%22filterValues%22%3A%5B%22USA%22%5D%7D%2C%7B%22filterName%22%3A%22functionCategory%22%2C%22filterValues%22%3A%5B%22Corporate%22%5D%7D%5D`
- `filters=` holds the filters as encoded text. Decoded it reads
  `[{"filterName":"country","filterValues":["USA"]},{"filterName":"functionCategory","filterValues":["Corporate"]}]`:
  - `country` = `USA`: jobs in the United States.
  - `functionCategory` = `Corporate`: all corporate jobs (software, IT support, data, science, finance and
    so on), and no warehouse or customer service jobs.
- `sort=RECENT`: newest first.
- Use `atoz.amazon`. The `atoz.amazon.work` address is the employee version of the site and asks for a login.
- The bot can't read that page directly (it is built in the browser), so it reads the same list from the
  amazon.jobs data feed: `FILTERS` in `companies/amazon.py` (`normalized_country_code[]=USA` and
  `job_function_id[]=job_function_corporate_80rdb4`, which is "Corporate").
- One search returns at most 10,000 jobs and this list has about 10,600, so it is read in two parts
  (`PARTS`): individual contributor jobs, then people manager jobs (the site's "Role type" filter).

### Apple: all US jobs
`https://jobs.apple.com/en-us/search?location=united-states-USA`
- `location=united-states-USA`: jobs in the United States, from every team.
- To read only some teams, add `&team=` followed by team codes joined with `+`, for example
  `&team=apps-and-frameworks-SFTWR-AF+machine-learning-and-ai-SFTWR-MCHLN` (pick teams on the site
  and copy the address).

### CVS Health: keyword "software"
`https://jobs.cvshealth.com/us/en/search-results?keywords=software`
- `keywords=software`: jobs that mention "software". Change the word after `keywords=` to search for
  something else (spaces are written `%20`).
- The bot sends the same search to the data feed behind the page, adding "United States only" and
  "newest first" (the page keeps those choices out of its address). The keyword is taken from the URL.

### CVS Health (Workday): Technology jobs
`https://cvshealth.wd1.myworkdayjobs.com/en-US/CVS_Health_Careers?jobFamilyGroup=e65dbadf6a50100168ed86fe4cf50001`
- `jobFamilyGroup=e65dbadf…`: the **Technology** job family. Workday filters are long IDs: pick a
  filter on the site and copy the ID from the address.
- The bot reads Workday's data feed, so in the code this filter is `applied_facets` in
  `companies/cvs_wd.py` (same ID).
- CVS Health lists the same jobs on both sites; a job found on both is sent only once.

### Goldman Sachs: US offices
`https://higher.gs.com/results?LOCATION=AZ|Albany|Atlanta|…|Wilmington&page=1&sort=POSTED_DATE`
- `LOCATION=`: offices to include, separated by `|`. Add or remove a city to change the list.
- No experience-level filter, so every level is listed (Analyst, Associate, Vice President and so on).
  Your title rules still drop senior roles.
- `sort=POSTED_DATE`: newest first. `page=1`: the bot changes this to read each page.

### Google: all US jobs
`https://www.google.com/about/careers/applications/jobs/results/?location=United%20States&sort_by=date`
- `location=United%20States`: jobs in the United States, at every level and job type.
- `sort_by=date`: newest first (only the order; the bot reads every page).
- Optional filters you can add: `&target_level=EARLY` (or `MID`, `ADVANCED`, `INTERN_AND_APPRENTICE`),
  `&employment_type=FULL_TIME`, `&q=software`.
- The bot keeps only jobs whose employer is Google (not YouTube, Waymo and so on).

### Lyft: US jobs
`https://app.careerpuck.com/job-board/lyft?locationId=l5xIqk1_`
- `locationId=l5xIqk1_`: the United States filter on Lyft's job board.
- The bot reads all of Lyft's jobs from the board's data feed and keeps the US ones itself
  (`companies/parsers/lyft.py`), which gives the same list.

### Meta: US offices
`https://www.metacareers.com/jobsearch/?sort_by_new=true&roles[0]=Full%20time%20employment&offices[0]=Irvine%2C%20CA&…&offices[32]=North%20America`
- `offices[0]=…`, `offices[1]=…`: each office to include (33 US offices plus "North America" for remote jobs).
  Add one by giving it the next number.
- `roles[0]=Full%20time%20employment`: full-time jobs only.
- `sort_by_new=true`: newest first.

### Uber: US jobs
`https://jobs.uber.com/en/jobs/?countries=United+States`
- `countries=United+States`: jobs in the United States, every team. Add `&team=Engineer` (repeat for more
  teams) to narrow it. The bot passes these filters to Uber's job API as they are.

### Dell: US jobs
`https://enterpriseplatform.dell.com/hcmUI/CandidateExperience/en/sites/careers/jobs?lastSelectedFacet=LOCATIONS&mode=location&selectedLocationsFacet=300000000471434`
- Dell, JPMorgan Chase, Ford, American Express and Oracle use **Oracle Recruiting Cloud**. In these addresses:
  - `selectedLocationsFacet=` / `locationId=`: the country (a long ID; this one is the United States).
  - `selectedPostingDatesFacet=7`: posted in the last 7 days (`30` for 30 days).
  - `selectedFlexFieldsFacets=%22AttributeChar6%7CTechnology%22`: a company-specific filter, here
    "AttributeChar6 = Technology" (`%22` is `"` and `%7C` is `|`).
  - `lastSelectedFacet` and `mode`: only remember what was clicked last; they don't change the list.
- In the code: `location_id`, `posted_within_days` and `flex_fields` in each company's file.

### IBM: US jobs, newest first
`https://www.ibm.com/careers/search?field_keyword_05[0]=United%20States&sort=dcdate_desc`
- `field_keyword_05[0]=United%20States`: the country. `sort=dcdate_desc`: newest first.
- In the code: `IBM_FILTERS` in `companies/ibm.py`.

### JPMorgan Chase: US, posted in the last 7 days
`https://jpmc.fa.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1001/jobs?lastSelectedFacet=POSTING_DATES&location=United+States&locationId=300000000289738&locationLevel=country&mode=location&selectedPostingDatesFacet=7`
- Oracle Recruiting Cloud (see Dell). `locationId=300000000289738` is the United States,
  `selectedPostingDatesFacet=7` is the last 7 days.

### Samsung: US, Software jobs
`https://sec.wd3.myworkdayjobs.com/Samsung_Careers?Location_Country=bc33aa3152ec42d4995f4791a106ed09&jobFamilyGroup=189767dd6c9201e189e3eaa6db299dc7`
- Workday sites put each filter in the address as `name=ID`:
  - `Location_Country=bc33aa31…`: the United States (the same ID on every Workday site).
  - `jobFamilyGroup=189767dd…`: the job family group, here Software.
- In the code: `applied_facets` in the company's file, with the same names and IDs.

### Disney: US jobs
`https://www.disneycareers.com/en/search-jobs?k=&l=&orgIds=391`
- Disney, Barclays and Comcast use **Radancy** career sites. `k=` is a keyword, `l=` a location, and
  `orgIds=` the company's own list (391 is Disney).
- The bot always adds the site's "Country: United States" filter, so `l=` can stay empty.

### Ford: US, posted in the last 7 days
`https://efds.fa.em5.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs?lastSelectedFacet=POSTING_DATES&location=United+States&locationId=300000000425727&locationLevel=country&mode=location&selectedLocationsFacet=300000000425727&selectedPostingDatesFacet=7`
- Oracle Recruiting Cloud (see Dell).

### American Express: US, Technology, posted in the last 7 days
`https://egug.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs?lastSelectedFacet=AttributeChar6&mode=location&selectedFlexFieldsFacets=%22AttributeChar6%7CTechnology%22&selectedLocationsFacet=300000000229164&selectedPostingDatesFacet=7`
- Oracle Recruiting Cloud (see Dell). `AttributeChar6|Technology` is the Technology job group.

### Netflix: US and Canada, newest first
`https://explore.jobs.netflix.net/careers?pid=790320175578&Region=ucan&domain=netflix.com&sort_by=new`
- `Region=ucan`: the US and Canada region. `sort_by=new`: newest first. `domain=netflix.com` names
  the company on the Eightfold job platform. `pid=` is just the job that was open on the page; it doesn't
  change the list.
- In the code: `filters` in `companies/netflix.py`.

### Microsoft: US jobs, remote included
`https://apply.careers.microsoft.com/careers?start=0&location=United+States&pid=1970393557048446&sort_by=distance&filter_include_remote=1&filter_include_relocation=0`
- Microsoft, Starbucks and PayPal use **Eightfold** career sites. In these addresses:
  - `location=United+States`: the country. `filter_include_remote=1`: include remote jobs.
  - `filter_job_category=technology`: a job category (Starbucks).
  - `start=`, `pid=`, `sort_by=` and `filter_include_relocation=` only control the page view. The bot
    asks for newest first and reads every page.
- In the code: `filters` in the company's file.

### Databricks, GoDaddy, Stripe: US jobs
- `https://www.databricks.com/company/careers/open-positions?department=all&location=United%20States`
- `https://careers.godaddy/jobs/search?page=1&query=&country_codes%5B%5D=US`
- `https://stripe.com/careers/search?locations=North+America--United+States`
- These careers pages (and Verkada's, Plexus's and SeekOut's below) show the jobs of the company's
  **Greenhouse** job board. The bot reads the whole board and keeps the US jobs, which is the same list.
  `board` in the company's file is the board's name (`job-boards.greenhouse.io/<board>`).

### Oracle: US, posted in the last 7 days
`https://eeho.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_45001/jobs?lastSelectedFacet=POSTING_DATES&mode=location&selectedLocationsFacet=300000000149325&selectedPostingDatesFacet=7`
- Oracle Recruiting Cloud (see Dell).

### Starbucks: US, Technology
`https://apply.starbucks.com/careers?start=0&location=United+States&pid=481080822567&sort_by=distance&filter_include_remote=1&filter_include_relocation=0&filter_job_category=technology`
- Eightfold (see Microsoft). `filter_job_category=technology`: Technology jobs.

### Mary Kay: IT jobs
`https://marykay.referrals.selectminds.com/et/Rk2qq3en/landingpages/information-services-amp-technology-opportunities-14`
- A fixed page of Mary Kay's job site listing its IT ("Information Services & Technology") openings.
  The page has no filters in its address; the bot reads the jobs listed on it.

### Plexus Worldwide, Verkada, SeekOut
- `https://plexusworldwide.com/careers` (Greenhouse board `plexusworldwidellc`)
- `https://www.verkada.com/careers/` (board `verkada`)
- `https://www.seekout.com/company/careers/roles/` (board `seekout`)
- Greenhouse (see Databricks): the bot keeps the US jobs.

### PayPal: US jobs
`https://paypal.eightfold.ai/careers?domain=paypal.com&start=0&location=United+States&pid=274923927529&sort_by=distance&filter_include_remote=1&filter_include_relocation=0`
- Eightfold (see Microsoft). The `ref_src=` part of the copied link is a tracking code and was left out.
- PayPal moved here from its Workday site, which refused most automated requests.

### Barclays: US jobs
`https://search.jobs.barclays/search-jobs?k=&l=United+States&orgIds=13015`
- Radancy (see Disney). `orgIds=13015` is Barclays.

### State Street: US, Technology
`https://statestreet.wd1.myworkdayjobs.com/en-US/Global?Location_Country=bc33aa3152ec42d4995f4791a106ed09&jobFamilyGroup=56250981e7cb01b9a0c0c6893041490c`
- Workday (see Samsung). `jobFamilyGroup=56250981…` is Technology. The copied link pointed at one job
  (`/details/AI-Orchestration-Engineer_R-794426`); that part is left out so the address shows the list.

### Workiva: all jobs (US kept)
`https://workiva.wd503.myworkdayjobs.com/careers`
- Workday with no filters. The bot keeps US jobs, judging by each job's location in its address
  (`/job/USA---Remote/...`, `/job/Remote---MA/...`).

### Voya Financial: one job family (US kept)
`https://godirect.wd5.myworkdayjobs.com/voya_jobs?jobFamilyGroup=501d456ddb5410d2886ad131b5b65c27`
- Workday (see Samsung). `jobFamilyGroup=501d456d…` is the job family from your link. The bot keeps US jobs.

### Mastercard: US jobs
`https://careers.mastercard.com/us/en/search-results`
- Mastercard and CVS use **Phenom** career sites (see CVS). The link has no filters; the bot adds
  "United States of America" (about 110 of 480 jobs). Add `?keywords=...` to search for a word.

### CapitalG: portfolio jobs in the US, last 7 days
`https://careers.capitalg.com/jobs?locations=United+States&postedSince=P7D`
- A job board of CapitalG's portfolio companies (Gusto, Stripe and others), run on Consider.
- `locations=United+States`: US jobs. `postedSince=P7D`: posted in the last 7 days (`P30D` for 30).
- The Telegram message shows each job's company under 🏢.
- In the code: `QUERY` in `companies/capitalg.py`.

### Whitepages
`https://recruiting.paylocity.com/recruiting/jobs/All/e3c2cebf-3823-40f0-8b38-b57243d71f11/WHITEPAGES-INC`
- A **Paylocity** job board. The long ID is Whitepages' company ID. The page lists every opening; the bot
  keeps the US ones.

### Comcast: US jobs
`https://jobs.comcast.com/search-jobs?k=&l=United+States&orgIds=45483`
- Radancy (see Disney). `orgIds=45483` is Comcast.

### ByteDance: graduate jobs in the US
`https://joinbytedance.com/search?recruitment_id_list=201&job_category_id_list=&subject_id_list=&location_code_list=&keyword=&limit=12&offset=0`
- `recruitment_id_list=201`: the "Graduates" job type. `job_category_id_list=`, `subject_id_list=` and
  `location_code_list=` are empty (all teams, programs and places). `limit` and `offset` are paging.
- The bot reads this list from ByteDance's job API and keeps the US jobs.

### Greenhouse board links (Honeycomb, Fanatics, Grafana, Twilio, Tailscale, GitLab, Mozilla, Hudl)
A `job-boards.greenhouse.io/<board>` address is the company's Greenhouse board. Its filters, as the bot reads them:
- `offices%5B%5D=<id>` (`offices[]=`): an office. Jobs in that office **or any office under it** count, as on
  the board page. With an office filter, the bot doesn't also check the country.
- `departments%5B%5D=<id>`: a department, with its sub-departments.
- `field_<id>%5B%5D=<value id>`: a company-made category. The bot matches it by the category's name.
- `error=true` (in your Grafana link) is left over from the page and does nothing.
- In the code: `offices=`, `departments=` and `categories=` in the company's file.

| Company | Board | Filter in the link |
|---|---|---|
| Honeycomb Insurance | `honeycombinsurance` | office 4003948005 = United States |
| Fanatics Collectibles | `fanaticscollectibles` | office 4018558009 = United States; Career Site Categories = Data & Analytics, Design/Creative & Social, Engineering & Technology, Strategy & Corporate Development |
| Grafana Labs | `grafanalabs` | office 4087956004 = USA (Remote) |
| Twilio | `twilio` | office 74918 = USA (and its offices) |
| Tailscale | `tailscale` | office 4008466005 = Remote (United States) |
| GitLab | `gitlab` | department 4011044002 = Engineering (and its sub-departments); US jobs kept by location |
| Mozilla | `mozilla` | office 77552 = Remote US |
| Hudl | `hudl` | office 83416 = USA - All Locations (and its offices) |

A job can be listed in more than one office, so a US-office filter can also show, say, a "Remote (Canada)"
job that is open in the US too. The board page shows the same.

### Terzo, Affirm: whole board, US kept
- `https://job-boards.greenhouse.io/terzo`, `https://job-boards.greenhouse.io/affirm`
- No filters in the links; the bot keeps the US jobs, as for every company.

### Coinbase, Samsara, Cloudflare, Dropbox: careers pages on Greenhouse
- `https://www.coinbase.com/careers/positions?location=remote+usa%2Cca%2Cny%2Cnc%2Ctx`: `location=` lists
  Remote USA, CA, NY, NC and TX. The bot keeps every US job on the `coinbase` board, which is that list.
- `https://www.samsara.com/company/careers/roles`: the `samsara` board. Its locations ("Remote - AZ") don't
  always say the country, so the bot uses the board's "USA" office group.
- `https://www.cloudflare.com/careers/jobs/?location=US`: the `cloudflare` board. Its locations are work
  styles ("Hybrid"), so the bot keeps jobs with a US office ("Austin, TX", "Remote US") and shows that office.
- `https://www.dropbox.jobs/en/jobs/?search=&location=Remote+-+US%3A+All+locations&pagesize=20#results`: the
  `dropbox` board, jobs in its "US" office (all "Remote - US" locations). `pagesize=20` is only the page view.

### Accenture: US Early Career jobs
`https://www.accenture.com/us-en/careers/jobsearch?jt=Early%20Career`
- `us-en`: the US site, so US jobs. `jt=Early%20Career`: the Experience filter, "Early Career".
- The bot sends the same search to the page's job feed, newest first.
- In the code: `JOB_FILTERS` in `companies/accenture.py`.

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
| `MAX_SEEN_JOBS` | No | `5000` | Saved jobs per company; above it, the oldest ones no longer listed are dropped |
| `COMPANIES` | No | `apple` | Comma-separated slugs (the workflows pass all 72) |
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
