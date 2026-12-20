# Company Jobs Notifier

Got bored checking careers page for major tech companies so I vibe coded a Job Notifier (Scrapes every hour).


A fully automated job-board monitor that scrapes career pages across 43 tech and finance companies, deduplicates listings against a persisted state store, and sends Telegram digests (9 AM, 3 PM, 6 PM and 9 PM) with every new opening. Runs on GitHub Actions, triggered every hour.

> **Operations guide:** current status, every company's configuration, filters, triggers and runbooks are in [docs/OPERATIONS.md](docs/OPERATIONS.md).

## Features

- **43 companies out of the box** — Adobe, Amazon, Atlassian, American Express, Apple, Capital One, Cerebras, Cisco, CVS Health (two adapters), Databricks, Dell, Disney, DoorDash, Ford, GoDaddy, Goldman Sachs, Google, HP, IBM, Intel, Intuit, JPMorgan Chase, Lyft, Meta, Microsoft, Netflix, NVIDIA, Oracle, Palo Alto Networks, Paramount, PayPal, Pinterest, Red Hat, Reddit, Salesforce, Samsung, Snowflake, Spotify, Stripe, Uber, Yahoo, and Zscaler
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
| Workday jobs API (`companies/platforms/workday.py`) | Adobe, Capital One, Cisco, CVS (Workday), HP, Intel, NVIDIA, Palo Alto Networks, PayPal, Red Hat, Salesforce, Samsung, Yahoo |
| Greenhouse boards API (`companies/platforms/greenhouse.py`) | Databricks, DoorDash, GoDaddy, Pinterest, Reddit, Stripe, Zscaler |
| Oracle Recruiting Cloud API (`companies/platforms/oracle_hcm.py`) | American Express, Dell, Ford, JPMorgan Chase, Oracle |
| Ashby / Lever / Eightfold | Cerebras, Snowflake / Spotify / Netflix |
| Company-specific | Amazon (`search.json`), Atlassian (JSON in its careers page), Disney (Radancy results), Intuit (Radancy results), Apple (embedded JSON), CVS (HTML), Goldman Sachs, Google (`AF_initDataCallback`), IBM (search API), Lyft (CareerPuck API), Meta (GraphQL), Microsoft (Eightfold PCSX), Paramount (SuccessFactors HTML), Uber (in-page API fetch) |

Per-company pages, site-side filters and notes are in [docs/OPERATIONS.md](docs/OPERATIONS.md#companies-43).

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
| `COMPANIES` | No | `apple` | Comma-separated slugs (the workflows pass all 43) |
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
