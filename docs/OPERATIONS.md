# Job Notifier: Status, Configuration and Runbook

Last updated: 2026-12-20. Repo: `indira1vik/company-job-notifier` (started 2026-12-20 from `nishalcr/Job_Notifier`,
a fork of `rohitdanti/FAANG-Job-Notifier`).

## Current status

- **Running on GitHub since 2026-12-20,** started every hour by cron-job.org. A run takes about 9 minutes.
  Digests go out at 9 AM, 3 PM, 6 PM and 9 PM Arizona time.
- **Workday (11 companies) refused the first request in both first runs of this repo.** A new repo has no saved
  Workday jobs, so a first read needs every page, which is what Cloudflare refuses. Their saved jobs from the old
  repo (Dec 18 to 20) let a run read only the newest pages; from the old repo Workday was read most of the time.
  Capital One and Salesforce (Workday wd12) are not affected.
- **AMD was removed** on 2026-12-20: its careers host (iCIMS/Jibe) had not answered since 2026-12-17, from GitHub
  or a home connection.
- **Spotify lists no jobs** (checked 2026-12-20 on its Lever board). The adapter accepts that only while the
  board itself says so.
- **Check everything:** `python tools/check_bot.py` (see "Check that the bot works" below).
- Tests: `python -m pytest -q` (also run by `.github/workflows/tests.yml` on every code push).

## How a run works

1. **Trigger.** A cron-job.org job (the user's account) POSTs a `workflow_dispatch` to
   `.github/workflows/scrape.yml` every hour, using a fine-grained GitHub token.
   GitHub's own `schedule:` trigger is not used: it fired too rarely.
2. **Scrape.** `scraper.py` reads every company's **complete** current US listing, one company at a time.
   Sites that serve listings as data (Oracle, Eightfold, Microsoft, Amazon, Apple, IBM, Intuit, Workday wd12)
   fetch 4 pages of that company at a time (`page_concurrency`). Brief server errors (429/5xx) are retried.
   A company taking over 10 minutes is stopped and counted as failed (`COMPANY_TIMEOUT_SECONDS`). One read only
   in part keeps its new jobs but also counts as failed. The other Workday companies are the exception to
   full reads: see "Workday limits".
   Reading the full list, not just the newest pages, is what guarantees no job is missed: some sites do not
   sort by post date (Amazon), and Workday jobs can go live with an earlier post date, landing deep in the list.
3. **Decide what is new.** The current listing is compared with `seen_jobs/<slug>.json`; any job not in it is new. A new job is alerted if:
   - it passes the title filters and is in the US;
   - another adapter for the same employer has not already sent it (CVS has two);
   - its post date, when known, is within 30 days (`MAX_ALERT_AGE_DAYS`), so jobs open since before the bot tracked them are not alerted.
   Every opening is alerted, including several openings with the same title.
   Jobs that fail a check are marked seen silently. Special cases:
   - **First run for a company** (no saved state): its current jobs are saved without alerts.
   - **Flood guard:** if 50+ jobs look new while under 10% of the saved jobs are still listed, the site most
     likely changed its job IDs. Everything is saved without alerts and a warning goes in the digest.
4. **Details.** After each company, every job about to be alerted has its page opened once (`core/details.py`) to read
   the pay range, years of experience and Remote/Hybrid/Onsite. The cap is 40 jobs and 150 s per company.
   Jobs that need more than `MAX_YEARS_EXPERIENCE` (2) are saved without alerts. Jobs with no readable years are kept.
5. **Queue.** New jobs are added to `seen_jobs/_digest.json` and marked seen (`core/digest.py`).
   Nothing is sent to Telegram during the day.
6. **Digest.** The first run to finish at or after each of `DIGEST_HOURS` (9, 15, 18, 21, `ALERT_TIMEZONE`) sends
   everything queued as one digest, grouped by company, split into numbered parts over 3800 characters. A
   final message lists scraper issues (broken/recovered companies, flood-guard warnings) since the
   last digest. The first digest of a day is sent even with nothing new ("No new matching jobs"), so a silent
   morning means something is wrong; later empty ones are skipped.
   - Jobs leave the queue as soon as the part holding them is delivered; `last_sent` (date and hour) is set
     only when everything went out. If a send fails, the next run retries just the undelivered parts.
7. **Save.** The workflow commits `seen_jobs/` (queue included; push retried up to 5 times).

### Message format

```
📬 Job digest · Thu, Nov 12, 3 PM · 3 new jobs

Snowflake · 1
• Software Engineer                      (title links to the posting)
    📍 Bellevue, WA  🗓 Oct 22
    💰 $160K–$230K  🧑‍💻 2+ yrs  🏠 Hybrid
    🏢 Engineering  🆔 R1004306
```

Missing details are left out. Pay is found on roughly two thirds of postings. Amazon, Google, Meta,
Apple, NVIDIA, JPMC, Dell and IBM often show no readable range. Work type is a best guess
from the page text.

Issues message (after the jobs, only if there were any):
- `<Company>: Broken for 3 consecutive runs. Last error: …` (`HEALTH_FAILURE_THRESHOLD`).
- `<Company>: Recovered ✅` when it works again.
- Health state lives in `seen_jobs/_health.json`; queued issues in `seen_jobs/_digest.json`.

To get a digest early (e.g. testing), lower `last_sent` in `seen_jobs/_digest.json`, or run with
`DIGEST_HOURS=0`.

## Never sending the same alert twice

| Risk | Protection |
|---|---|
| Run dies while sending the digest | Jobs removed from the queue per delivered part, not at the end |
| Run dies between queueing and marking seen | Queue written first; a job already queued is not queued again |
| Same digest sent twice | `last_sent` date and hour in `_digest.json` |
| State push fails (GitHub 500) | Push retried 5× with backoff; error annotation if all fail |
| Job times out before saving | Scraper step timeout (50 min) < job timeout (60 min), so the save step always runs |
| Telegram reply lost after posting | Read timeout counts as sent; only connect errors are retried |
| Queued run uses stale state | Checkout uses `ref: ${{ github.ref_name }}` (branch tip); concurrency group `seen-jobs-state` |
| Seeding during an outage wipes state | `tools/full_scrape.py` merges into the store and skips companies that return 0 jobs |
| Old entries pruned then re-seen | Only jobs no longer listed are dropped, and only after a complete read (`MAX_SEEN_JOBS` = 7500) |
| Site changes its job IDs | Flood guard: saved without alerts, one warning in the digest |
| Same job on both CVS feeds in one run | Companies run one at a time, and the second feed checks the first one's saved jobs |

In the week before these fixes, 1 duplicate was found in 958 alerts; it was caused by a failed push.

## Filters (`core/filters.py`)

Target: **US only**, **early-career software, mobile, FDE, AI/ML, data engineer and support roles, plus junior data roles**,
individual contributors. To change what you get, edit the lists at the top of `core/filters.py`.

- **Wanted titles** (whole words, any case, plurals count), `WANTED_TITLE_KEYWORDS`:
  - software engineer/engineering, software development engineer, any developer ("Java Developer"; not "Developer Relations" or "Engineer, Developer Platform"), SDE, SWE, full stack, frontend, backend;
  - mobile: Android, mobile developer/engineer, iOS developer/engineer;
  - forward deployed engineer/engineering, FDE;
  - AI and ML: AI engineer/developer/software/research/researcher/scientist, applied AI, AI/ML, agentic, AI agent, LLM,
    GenAI, generative AI, machine learning, ML engineer, MLE, deep learning, applied scientist. Plain "AI" is not
    used: it also matched HR, legal and design jobs (about 200 such titles in the saved jobs);
  - data engineer (data analysts and data scientists only with an early-career level, below);
  - IT help desk, helpdesk, IT support, technical support, tech support.
  - Common typos ("Enginner") and joined levels ("SWE2") are normalized first.
- **Early-career titles** (`EARLY_CAREER_KEYWORDS` + `EARLY_CAREER_ROLE_KEYWORDS`): a title with new grad, graduate,
  entry level, early career, early in career, junior, jr, associate or level one ("Engineer I", "Analyst 1") is also kept when it names
  tech work (software, developer, data, analytics, BI, business/systems analyst, AI, ML, IT, cyber, security engineer,
  cloud, DevOps, SRE, systems development engineer, network engineer; "technology" too, but not next to just
  "associate"). This covers junior data roles ("Junior Data Analyst", "Data Engineer I", "Associate, Data
  Scientist"). Early-career titles without tech work ("Junior Territory Sales Executive", "Quality Engineer 1") are not.
- **Years of experience** (`MAX_YEARS_EXPERIENCE = 2`): a job whose page needs 3 or more years is dropped ("2+" and "2–4" are
  kept). When several are needed the highest counts; between alternatives ("5+ years, or 3+ with a Master's") the lowest.
  Years that are only preferred do not count (shown as "5+ yrs preferred"), and a job with no readable years is kept.
- **Levels:** a title naming one of `EXCLUDED_LEVEL_KEYWORDS` (senior, sr, staff, principal, lead, distinguished,
  fellow, vice president, SMTS/LMTS/PMTS) is dropped, unless it also names an early-career level
  (`TARGET_LEVEL_KEYWORDS`, e.g. "Software Engineer, New Grad / Senior"). "Senior Associate" and "Principal Associate"
  (Capital One, JPMorgan) count as senior. Remove "senior" and "sr" to get senior jobs too.
- **Dropped:**
  - Managers, directors ("Dir,"), supervisors, TPMs, "head of", leaders, interns and co-ops.
  - Executives, including VP (at Goldman too, where it is a level above Associate).
  - Customer-facing roles: sales, pre-sales, solutions, customer, field, support, partner, consulting and technical-marketing engineers; solutions architects, consultants, developer advocates, business/content/curriculum developers, account executives.
  - Specialists, recruiters, contractors, administrative and business-partner roles.
  - Hardware, chip, fab, data-center, automotive and audio/visual engineering, unless the title also says software.
- **Core-role override:** a title naming a core role (`CORE_ROLE_PHRASES`: software engineer/developer, SDE, SWE,
  full stack, frontend/backend, Android/mobile/iOS engineer or developer, forward deployed engineer, IT support,
  help desk, technical support) is kept despite
  a non-software or hardware phrase, e.g. "IT Support Specialist", "Help Desk Technician",
  "Software Engineer III – AI Enablement". Manager, intern and executive phrases still drop it.
- **Site-side searches:** some companies only ask their site for some jobs (Amazon Corporate, CVS
  keyword "software", CVS Workday Technology family). Jobs outside those searches are not seen at all. Each
  company's search is explained in the README under "Companies".
- **Audit tool:** `python tools/filter_audit.py --show 20` lists every stored job the filters drop, grouped by the rule that dropped it.

- **US check:**
  - API country filters where the site has them; otherwise location text (`companies/platforms/json_api.is_us_location`) or Workday job paths (`companies/platforms/workday.is_us_posting`).
  - "Toronto, ON, CA" is treated as Canada.

Widening a filter does not resend old jobs: every listed job is already saved as seen, matching or not. It
applies to new postings from then on. To also get recent jobs the old filter dropped, see "Widen filters" below.

## Companies (101)

Every run reads each company's full listing; the page limits in each company file only need to exceed the site's page count.

| Slug | Company | Source | Pages | Site-side filter |
|---|---|---|---|---|
| `amazon` | Amazon | amazon.jobs `search.json` | 250 / 250 | US, Corporate job function (all corporate categories); read in two parts (non-manager, manager) because one search returns at most 10,000 |
| `apple` | Apple | search page embedded JSON | 2 / 400 | US, all teams |
| `cvs` | CVS Health | jobs.cvshealth.com (Phenom feed) | all | keyword "software", US |
| `cvs_wd` | CVS Health (Workday) | Workday | 2 / 6 | tech job family; shares IDs with `cvs` |
| `goldman-sachs` | Goldman Sachs | higher.gs.com | 2 / 100 | US offices, all levels |
| `google` | Google | careers page JSON | 5 / 150 | US, all levels and job types |
| `lyft` | Lyft | CareerPuck API | 1 / 1 | US locations (all departments) |
| `meta` | Meta | GraphQL | 1 / 1 | full-time, US offices, newest |
| `salesforce` | Salesforce | Workday | 3 / 6 | US |
| `uber` | Uber | jobs.uber.com API (in-page fetch) | all | US (`countries=`), all teams |
| `nvidia` | NVIDIA | Workday | 6 / 60 | US |
| `hp` | HP | Workday | 3 / 50 | US |
| `samsung` | Samsung | Workday | 3 / 50 | US, Software job family |
| `cisco` | Cisco | Workday | 5 / 50 | US from job path |
| `disney` | Disney | disneycareers.com (Radancy, `platforms/radancy.py`) | all (~5 pages) | US country facet |
| `paypal` | PayPal | Eightfold PCSX at paypal.eightfold.ai (in-page fetch) | all | US, remote included (moved from Workday Dec 2026) |
| `intel` | Intel | Workday | 3 / 50 | US from job path |
| `yahoo` | Yahoo | Workday | 3 / 50 | US |
| `redhat` | Red Hat | Workday | 3 / 50 | US |
| `capitalone` | Capital One | Workday (wd12) | 5 / 50 | US from job path |
| `paloalto` | Palo Alto Networks | Workday `panwexternalcareers` | 4 / 50 | US from job path |
| `adobe` | Adobe | Workday `external_experienced` | 20 / 50 | US; not sorted newest-first, so all pages are read |
| `jpmc` | JPMorgan Chase | Oracle Recruiting Cloud | all | US, posted in the last 7 days |
| `dell` | Dell | Oracle Recruiting Cloud (site `careers`) | all | US |
| `ford` | Ford | Oracle Recruiting Cloud | all | US, posted in the last 7 days |
| `amex` | American Express | Oracle Recruiting Cloud | all | US, Technology (`AttributeChar6`), last 7 days |
| `oracle` | Oracle | Oracle Recruiting Cloud `CX_45001` | all | US, posted in the last 7 days |
| `ibm` | IBM | ibm.com search API | all | US, all levels, newest |
| `paramount` | Paramount | SuccessFactors HTML | 2 / 10 | US (client-side), newest |
| `netflix` | Netflix | Eightfold API | all | US and Canada (`Region=ucan`), newest |
| `microsoft` | Microsoft | Eightfold PCSX (in-page fetch, `platforms/pcsx.py`) | all | US, remote included |
| `doordash` | DoorDash | Greenhouse `doordashusa` | all | US |
| `reddit` | Reddit | Greenhouse | all | US |
| `stripe` | Stripe | Greenhouse | all | US offices |
| `databricks` | Databricks | Greenhouse | all | US |
| `zscaler` | Zscaler | Greenhouse | all | US |
| `godaddy` | GoDaddy | Greenhouse | all | US |
| `pinterest` | Pinterest | Greenhouse | all | US |
| `snowflake` | Snowflake | Ashby | all | US |
| `cerebras` | Cerebras | Ashby | all | US |
| `atlassian` | Atlassian | JSON embedded in the atlassian.com careers page | all | US (location text) |
| `intuit` | Intuit | jobs.intuit.com (Radancy) results | all (~6 pages; not sorted by date) | US country facet |
| `spotify` | Spotify | Lever | all | US |
| `starbucks` | Starbucks | Eightfold PCSX (in-page fetch) | all | US, Technology category, remote included |
| `marykay` | Mary Kay | SelectMinds "IT opportunities" page HTML | 1 page | IT jobs (fails loudly if the page fills up) |
| `plexus` | Plexus Worldwide | Greenhouse `plexusworldwidellc` | all | US |
| `verkada` | Verkada | Greenhouse | all | US |
| `seekout` | SeekOut | Greenhouse | all | US |
| `barclays` | Barclays | search.jobs.barclays (Radancy) | all | US country facet |
| `statestreet` | State Street | Workday (wd1) | 3 / 200 | US, Technology job family |
| `workiva` | Workiva | Workday (wd503) | 3 / 200 | US from job path |
| `voya` | Voya Financial | Workday `godirect` / `voya_jobs` | 3 / 200 | job family from the link, US from job path |
| `mastercard` | Mastercard | careers.mastercard.com (Phenom feed, `platforms/phenom.py`) | all | US |
| `capitalg` | CapitalG (portfolio) | careers.capitalg.com (Consider API, in-page fetch with the page's CSRF token) | all | US, posted in the last 7 days; jobs at portfolio companies |
| `whitepages` | Whitepages | Paylocity board (embedded `pageData`) | all | US |
| `comcast` | Comcast | jobs.comcast.com (Radancy) | all | US country facet |
| `bytedance` | ByteDance | jobs.bytedance.com search API | all (~3 requests) | Graduates (`recruitment_id_list=201`); US kept locally |
| `honeycomb` | Honeycomb Insurance | Greenhouse `honeycombinsurance` | all | office: United States |
| `accenture` | Accenture | accenture.com job search feed (`findjobs`) | all | US site, Experience = Early Career, newest |
| `coinbase` | Coinbase | Greenhouse | all | US (location text) |
| `terzo` | Terzo | Greenhouse | all | US |
| `samsara` | Samsara | Greenhouse | all | office group: USA |
| `fanatics` | Fanatics Collectibles | Greenhouse `fanaticscollectibles` | all | office: United States; 4 Career Site Categories |
| `grafana` | Grafana Labs | Greenhouse `grafanalabs` | all | office: USA (Remote) |
| `affirm` | Affirm | Greenhouse | all | US |
| `cloudflare` | Cloudflare | Greenhouse | all | US offices (locations are work styles); office shown as location |
| `twilio` | Twilio | Greenhouse | all | office group: USA |
| `tailscale` | Tailscale | Greenhouse | all | office: Remote (United States) |
| `gitlab` | GitLab | Greenhouse | all | department: Engineering; US (location text) |
| `dropbox` | Dropbox | Greenhouse | all | office: US |
| `mozilla` | Mozilla | Greenhouse | all | office: Remote US |
| `hudl` | Hudl | Greenhouse | all | office group: USA - All Locations |
| `bestbuy` | Best Buy | BrassRing search API (token from the home page) | all | Digital and Technology category; date is "last updated" |
| `workday` | Workday | Workday | 3 / 200 | US |
| `visa` | Visa | Workday | 3 / 200 | US, Engineering & Technology + Data Science & Analytics |
| `invesco` | Invesco | Workday | 3 / 200 | Technology job family; US from job path |
| `verizon` | Verizon | Workday (wd12, not limited) | all | Technology + Campus & Apprenticeships; US from job path. mycareer.verizon.com has a bot check, so it is not used |
| `qualcomm` | Qualcomm | Eightfold PCSX (in-page fetch) | all | US |
| `autodesk` | Autodesk | Eightfold PCSX (in-page fetch) | all | US, six tech categories, remote included |
| `bloomberg` | Bloomberg | bloomberg.avature.net HTML | all (12 a page) | US offices, technology/engineering/data; no posting dates |
| `target` | Target | corporate.target.com job search API | all (15 a page) | US, Corporate |
| `citi` | Citi | jobs.citi.com category pages (Radancy) | all (~65) | Technology category; US kept locally; no posting dates. robots.txt disallows /search-jobs/, so it is not used |
| `homedepot` | Home Depot | Job feed behind careers.homedepot.com (m-cloud.io) | all (100 a page) | US, corporate Technology |
| `lowes` | Lowe's | Phenom search data feed | all | US, Technology category |
| `tmobile` | T-Mobile | careers.t-mobile.com page data | all (10 a page) | Technology + Information Technology; no posting dates |
| `openai` | OpenAI | Ashby API | all | US kept locally. openai.com blocks bots, so the link's 5 locations are not applied |
| `datadog` | Datadog | Greenhouse API | all | Engineering department and its teams; US kept locally |
| `mongodb` | MongoDB | Greenhouse API | all | US cities recognised by name (list in `companies/mongodb.py`) |
| `figma` | Figma | Greenhouse API | all | US kept locally |
| `notion` | Notion | Ashby API | all | US kept locally |
| `ramp` | Ramp | Ashby API | all | US kept locally |
| `plaid` | Plaid | Ashby API | all | US kept locally |
| `robinhood` | Robinhood | Greenhouse API | all | US kept locally |
| `airbnb` | Airbnb | Greenhouse API | all | US kept locally |
| `roblox` | Roblox | Greenhouse API | all | Engineering + Early Career departments; US kept locally |
| `deloitte` | Deloitte | apply.deloitte.com HTML (Avature) | all (10 a page) | Technology and engineering areas; US kept locally; no posting dates |
| `axon` | Axon | Greenhouse API | all | Five job family groups; US kept locally |
| `carvana` | Carvana | Greenhouse API | all | Job pages are never opened (carvana.com has a bot check), so messages have no pay or years |
| `nextiva` | Nextiva | Greenhouse API | all | US kept locally (Scottsdale, Phoenix and Dallas recognised by name) |
| `onsemi` | onsemi | Oracle HCM REST API | all | US, posted in the last 7 days |
| `smartrent` | SmartRent | Greenhouse API | all | US kept locally |
| `simplify` | Simplify new-grad list | `listings.json` in the GitHub repo SimplifyJobs/New-Grad-Positions | 1 | Open US jobs of many companies; see below |

**Simplify's list** (not counted in the 101). Messages show each job's company after its title.
- Companies the bot reads itself are left out (matched by name; other spellings are in `OTHER_NAMES`).
- The Workday companies that often refuse the bot (`RARELY_READ`) are kept, under their own job IDs. They and `simplify`
  check each other's saved IDs (`shares_jobs_with`), so a job is sent once.
- Job pages of sites that do not allow bots (`NO_BOTS_SITES` in `core/details.py`, e.g. Tesla) are not opened; those jobs have no pay or years.

**Not possible to read directly** (their new-grad jobs can still come from Simplify's list): Tesla (403 Access Denied to automation), Fidelity (bot check), Walmart (robots.txt disallows its job search), LinkedIn (terms do not allow bots).

**Known behaviour:**
- Workday's wd1/wd5 data centers have maintenance windows (seen Saturday around 06:00 UTC).
- During one, requests redirect to an outage page, and several Workday companies show up as "broken" then "Recovered" in the digest's issues section.
- Capital One (wd12) is not affected.

### Workday limits

Workday's wd1/wd3/wd5 hosts sit behind Cloudflare, which counts requests per machine across all Workday companies
and answers 429 with a bot check (`cf-mitigated: challenge`) when there are too many. Full reads of all of them need
about 300 requests. The bot does not try to get past the check; it asks for less (`companies/platforms/workday.py`, `core/workday_schedule.py`):
- one request at a time, 3 seconds apart;
- each run reads a company's newest pages and stops after 2 pages in a row of saved jobs (Adobe is not sorted, so it is always read in full);
- at the end of a run one company, in turn, is read in full, to catch jobs that went live with an old post date;
- after the first refusal no more Workday requests are sent in that run, and the next run starts with the companies tried longest ago;
- a refused company is reported as failing only after 24 hours without a successful read (`waiting_since` marks
  when its wait began; `last_read` is only set by a real read).

Turns are saved in `seen_jobs/_workday.json`. wd12 (Capital One, Salesforce) has shown no limit and is read in full.

## Configuration

### GitHub repository secrets
- `TELEGRAM_BOT_TOKEN`: bot token from @BotFather.
- `TELEGRAM_CHAT_ID`: target chat.

### External trigger (cron-job.org)
- **Job:** every hour: one cron job, `0 * * * *`, time zone America/Phoenix. It sends `POST https://api.github.com/repos/indira1vik/company-job-notifier/actions/workflows/scrape.yml/dispatches` with body `{"ref":"main"}`.
- **Headers:** `Authorization: Bearer <fine-grained PAT>`, `Accept: application/vnd.github+json`.
- **Token:** the PAT needs Actions read/write on this repo only. Note its expiry date and renew it before then.

### Environment variables (`core/config.py`, `core/health.py`)

| Variable | Default | Meaning |
|---|---|---|
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | — | Telegram destination (required) |
| `COMPANIES` | `apple` locally; all 101 and `simplify` in the workflows | Comma-separated slugs to scrape |
| `ALERT_TIMEZONE` | `America/Phoenix` | Time zone for the digest hour and dates |
| `DIGEST_HOURS` | `9,15,18,21` | Hours (0–23) after which a digest is sent |
| `MAX_SEEN_JOBS` | `7500` | Saved jobs per company. Above it, the oldest jobs no longer listed are dropped after a complete read; listed jobs are never dropped (JPMorgan alone lists about 4,700) |
| `HEALTH_FAILURE_THRESHOLD` | `3` | Consecutive failures before a company is listed as broken in the digest |
| `PAGE_LOAD_TIMEOUT` | `30000` | Playwright page load timeout (ms) |
| `JOB_CARD_TIMEOUT` | `8000` | Selector wait timeout (ms) |
| `SCRAPE_ARTIFACTS_DIR` | `artifacts/` | Where failure diagnostics are saved |

Tunables in code:
- `scraper.py`: `COMPANY_TIMEOUT_SECONDS = 600`, `MAX_ALERT_AGE_DAYS = 30`, `FLOOD_KNOWN_SHARE = 0.1`, `FLOOD_MIN_JOBS = 50`.
- `companies/platforms/workday.py`: `MIN_INTERVAL_SECONDS = 3.0`; `core/runner.py`: `KNOWN_PAGES_TO_STOP = 2`; `core/workday_schedule.py`: `MAX_WAIT` = 24 hours.
- `core/notifier.py`: `MAX_MESSAGE_CHARS = 3800`.
- `core/details.py`: `TIME_BUDGET_SECONDS = 150`, `MAX_JOBS_PER_RUN = 40`, `MAX_TEXT_READS = 7` (waits for slow pages).
- Each company file sets its pages per run with `default_max_pages`.

### Workflows

| File | Purpose | Trigger | Timeout |
|---|---|---|---|
| `scrape.yml` | Regular run: queue new jobs, send the digest when due, commit `seen_jobs/` | cron-job.org every hour | 60 min (scraper step 50) |
| `full-scrape.yml` | Seed `seen_jobs/` without alerts | manual | 90 min |
| `send-recent.yml` | Send matching jobs posted on a given day, even if already seen | manual (`companies`, `posted_on`) | 15 min |

When adding a company, update the slug list in **both** `scrape.yml` places (input default and `COMPANIES` fallback) and in `full-scrape.yml`.

## Runbooks

### Local setup
```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\python -m playwright install chromium
```
Run the commands below with `.venv\Scripts\python` (Windows) or `.venv/bin/python` (macOS, Linux). Python 3.10 or newer.
For Telegram locally, put `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in a `.env` file (it is git-ignored).

### Check that the bot works
```bash
python tools/check_bot.py              # about 20 seconds; reads only
python tools/check_bot.py --send-test  # also sends a test message to Telegram (needs .env)
```
It checks, from what the bot did on GitHub: the hourly schedule (gaps between runs), recent runs, which companies
failed, Workday turns, that the newest saved job of every company still opens, how many saved jobs match your
titles, that the last digest went out on time, and (with a `.env`) the Telegram token and chat. OK, WARN or FAIL
per line; it exits with 1 on any FAIL. Pass `--every 90` if the cron interval changes.

Don't bulk-download hundreds of run logs. That trips GitHub's API rate limit for about an hour, which also blocks cron-job.org's trigger (same account).

### Check that jobs are extracted properly
```bash
python tools/check_companies.py                         # all companies, about 10 minutes
python tools/check_companies.py --company meta --show 5  # plus sample jobs to compare with the site
```
It reads the live sites and changes nothing. FAIL means jobs are being missed; WARN means look at the site by hand.
Run it once a month or so, and whenever a company has been quiet for longer than usual: a site can change its format
and still return a few jobs, as Meta did (10 of 865).

### Add a company
1. Find its job system and check the API from your machine:
   - Workday: `POST https://<host>/wday/cxs/<tenant>/<site>/jobs`.
   - Greenhouse: `boards-api.greenhouse.io/v1/boards/<board>/jobs`.
   - Others: Ashby, Lever, Oracle, Eightfold.
2. Create `companies/<slug>.py` using the shared builder (`workday_company`, `greenhouse_company`, `oracle_hcm_company`, `ashby_company`, `lever_company`, `eightfold_company`). Register it in `companies/registry.py`.
3. Test locally that it returns US jobs and that the matching titles look right.
4. Make sure its page limit (`default_full_scrape_max_pages`) is above the site's page count.
5. Add the slug to `scrape.yml` and `full-scrape.yml` and push. Its first run saves the current jobs silently; new jobs go into the digest from the run after.

### Widen filters or search scope
1. Change `core/filters.py` (or the company's site filter), add the titles to `tests/test_filters.py`, and run the tests.
2. Run `python tools/filter_audit.py --show 20` to check nothing real is still dropped.
3. Push. New postings that match are queued for the digest from the next run.
4. Optional: recent jobs the old filter dropped are already saved as seen and will not be sent. To get them,
   remove those keys from `seen_jobs/<slug>.json` (jobs first seen in the last few days that now pass the filter)
   and commit; the next run queues them if they were posted within 30 days.

A wider *site-side* search (for example a removed category filter) brings in jobs never saved before. The next run
queues those posted within 30 days and saves older ones quietly. If many jobs appear at once while the saved ones are
still listed, that is a real catch-up, not a flood.

### Catch up on jobs a fix now matches
`tools/send_recent.py --unseen --company <slugs>` reads deeper than a regular run and sends every matching job not in the seen store, then marks it seen. It needs `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`, and you must commit `seen_jobs/` afterwards. It sends right away (not via the digest). Regular runs already queue unseen jobs posted in the last 30 days, so this is rarely needed.

### Catch up on jobs that were seeded without alerts
Run **Send Jobs Posted On A Day** (`send-recent.yml`) with the companies and a date, or locally:
```bash
python tools/send_recent.py --company microsoft --posted-on 2026-10-23
```

### No morning digest, or runs stopped
0. The first digest of a day is sent even with no jobs, so a missing morning digest always means a problem.
   If runs are fine, check `seen_jobs/_digest.json`: undelivered jobs stay in `jobs` and the next run retries.
1. Check `gh run list`. If nothing has run in the last hour, the trigger is the problem.
2. Check the cron-job.org execution history for the job, and whether the job was auto-disabled after failures.
3. Check the PAT expiry date. A 401 means the token expired; a 403 rate limit usually clears within an hour.
4. Start a run by hand: GitHub → Actions → Multi-Company Jobs Notifier → Run workflow.

### The digest lists a company as "broken"
1. Look at `last_error` in `seen_jobs/_health.json` and the run's `scraper-diagnostics` artifact.
2. Test the company locally: `python scraper.py --company <slug>`. With no `.env`, this skips Telegram but still updates local seen state, so don't commit those files.
3. If it is a Workday refusal or maintenance redirect, wait. It recovers on its own.

## Change history (this fork)
- **2026-12-20 (new repo):**
  - Moved to `indira1vik/company-job-notifier`; cron-job.org starts a run every hour.
  - AMD removed. Titles narrowed to early-career software engineering and IT support (`core/filters.py`).
  - Folders: `core/` (engine), `companies/platforms/`, `companies/parsers/`, `tools/`; the unused `parser.py` removed.
  - Added `tools/check_bot.py`. Workday's waiting clock no longer pretends to be a read (`waiting_since`).
- **2026-12-20:**
  - Companies run one at a time, 10 minutes each; results are saved after every company.
  - Workday: far fewer requests, read in turns, stops when refused.
  - Meta (renamed data field: 10 of 865 jobs were read), Atlassian (jobs moved into the page) and Disney (moved to disneycareers.com) repaired.
  - Digests at 9 AM, 3 PM, 6 PM and 9 PM. Saved jobs capped at 7,500 per company. Partial reads count as failures.
  - Added `tools/check_companies.py`.
- **2026-09-27:**
  - Revived the original 10 companies.
  - Uber moved to an in-page API fetch.
  - Added health alerts.
  - Switched to the cron-job.org trigger.
- **2026-09/10:** grew to 37 companies through shared Workday, Oracle, Greenhouse, Ashby, Lever and Eightfold adapters.
- **2026-10-01:**
  - Scope widened to SWE, data, ML and AI at all levels.
  - Amazon switched to `search.json`.
- **2026-10-08:**
  - Added Pinterest, Palo Alto Networks and Adobe.
  - Added the duplicate protections above.
- **2026-10-29:** added Oracle and Cerebras.
- **2026-10-30:** added Atlassian and Intuit. Found runs missing jobs below the first pages (Amazon order, Workday backdated posts). Redesigned: every run reads every company's full list in parallel and compares it with the saved jobs; flood guard, per-company time limit, retries, tests. Salesforce and CVS (Workday) moved to the Workday API. Same-title rule removed. Filter audit: plurals, typos, scientist/researcher titles, Cisco Technical Leader, core-role override; 20 missed jobs from the previous week re-sent.
- **2026-11-11:** real-time alerts replaced by one daily digest at 8 AM Arizona time (`digest.py`); scraper issues moved into the digest.
- **2026-10-23:**
  - One message per run.
  - Job details (pay, experience, work type, team, ID).
  - Apple switched to embedded JSON.
