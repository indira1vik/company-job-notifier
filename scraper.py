#!/usr/bin/env python3
"""
Multi-company jobs notifier.
Scrapes configured careers pages every run, queues newly seen jobs, and sends them
to Telegram in a few digests a day (see core/digest.py).
"""

import argparse
import asyncio
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from playwright.async_api import async_playwright

from core import config
from core import workday_schedule
from companies.platforms.workday import GATE
from core.details import add_job_details, needs_too_many_years
from core.digest import queue_issue, queue_jobs, send_digest_if_due
from core.health import BROKEN, load_health, record_result, save_health
from core.notifier import verify_bot
from core.runner import KNOWN_PAGES_TO_STOP, LAST_ERRORS, LAST_STATS, ReadStats, collect_jobs
from core.state import (
    filter_new_jobs,
    is_seen_elsewhere,
    load_seen_jobs,
    mark_jobs_seen,
    passes_title_filters,
    posted_date,
    prune_seen_jobs,
    seed_seen_jobs,
)

# A company taking longer than this is stopped and counted as failed, so one stuck
# site cannot hold up the whole run (its jobs are picked up on the next run).
COMPANY_TIMEOUT_SECONDS = 600

# Jobs seen for the first time are alerted only if posted within this many days;
# older ones (open since before the bot tracked them) are marked seen quietly.
MAX_ALERT_AGE_DAYS = 30

# If a company's listing suddenly contains almost none of the jobs already saved for
# it (under FLOOD_KNOWN_SHARE) while many look new (FLOOD_MIN_JOBS or more), the site
# most likely changed its job IDs: everything is marked seen without alerts and a
# warning goes in the digest, instead of re-sending every job. (A listing where many jobs are new
# but most known ones are still there is a real catch-up and is alerted normally.)
FLOOD_KNOWN_SHARE = 0.1
FLOOD_MIN_JOBS = 50


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Scrape configured company career sites and send alerts.")
    parser.add_argument(
        "--company",
        action="append",
        dest="companies",
        help="Company slug to scrape. Repeat or pass a comma-separated list.",
    )
    return parser.parse_args()


def _looks_like_id_change(new_jobs: list[dict], listed_jobs: list[dict]) -> bool:
    """True if many jobs look new while almost none of the saved ones are still listed."""
    known = len(listed_jobs) - len(new_jobs)
    return len(new_jobs) >= FLOOD_MIN_JOBS and known < FLOOD_KNOWN_SHARE * len(listed_jobs)


def _too_old(job: dict, today) -> bool:
    posted = posted_date(job.get("source_posted", ""), today)
    return posted is not None and (today - posted).days > MAX_ALERT_AGE_DAYS


async def _run_company_scrape(browser, slug: str, to_alert: list, read_in_full: bool) -> tuple[bool, str]:
    """
    Scrape one company. Returns (ok, error message). New jobs to alert on are added to to_alert.

    read_in_full=False lets a newest-first site stop at the pages already saved.
    """
    runtime_config = None

    try:
        runtime_config = config.get_company_runtime(slug)
        pages = max(runtime_config.max_pages, runtime_config.full_scrape_max_pages)
        known = None
        if runtime_config.definition.newest_first and not read_in_full:
            known = set(load_seen_jobs(slug))
        unique_jobs = await collect_jobs(browser, runtime_config, pages, known)
        error = LAST_ERRORS.get(slug, "")
        stats = LAST_STATS.get(slug) or ReadStats()

        if not unique_jobs:
            if not error and runtime_config.definition.allow_empty_results:
                print(
                    f"[scraper] WARNING: No jobs were extracted for "
                    f"{runtime_config.display_name}. Treating as non-fatal for this company."
                )
                return True, ""

            print(f"[scraper] No jobs were extracted for {runtime_config.display_name}.")
            return False, error or "No jobs extracted. The page structure may have changed."

        # A partial read still yields new jobs, but the company is reported as failing
        # so that a list that is never read to the end does not look healthy.
        result = (False, f"Only part of the list was read. {error}") if error else (True, "")

        if not load_seen_jobs(runtime_config.slug):
            # First run for a company: record its current jobs without alerting.
            seed_seen_jobs(runtime_config, unique_jobs)
            print(f"[{runtime_config.slug}] First run: saved {len(unique_jobs)} current job(s) without alerts")
            return result

        new_jobs = filter_new_jobs(runtime_config, unique_jobs)
        print(f"[{runtime_config.slug}] New jobs (not seen before): {len(new_jobs)}")
        if _looks_like_id_change(new_jobs, unique_jobs):
            mark_jobs_seen(runtime_config, new_jobs)
            message = (
                f"{len(new_jobs)} of {len(unique_jobs)} listed jobs looked new and almost none of the "
                "saved ones are still listed, so the site probably changed its job IDs. They were "
                "saved without alerts; check the adapter."
            )
            print(f"[{runtime_config.slug}] Flood guard: {message}")
            queue_issue(runtime_config.display_name, message)
            return result

        skipped = []
        today = datetime.now(ZoneInfo(config.ALERT_TIMEZONE)).date()
        for job in new_jobs:
            if not passes_title_filters(job.get("title", ""), runtime_config):
                skipped.append(job)
            elif _too_old(job, today):
                skipped.append(job)
            elif is_seen_elsewhere(job, runtime_config.definition.shares_jobs_with):
                skipped.append(job)
            else:
                to_alert.append(job)
        if skipped:
            print(f"[{runtime_config.slug}] Skipped {len(skipped)} job(s) (title filter, posted over {MAX_ALERT_AGE_DAYS} days ago, or already alerted by a sibling adapter)")
        mark_jobs_seen(runtime_config, skipped)

        if to_alert:
            print(f"[{runtime_config.slug}] Found {len(to_alert)} new job(s) for the digest:")
            for job in to_alert:
                print(f"  - {job['title']}")
        else:
            print(f"[{runtime_config.slug}] No new jobs to notify.")

        if stats.complete:
            dropped = prune_seen_jobs(runtime_config.slug, unique_jobs)
            if dropped:
                print(f"[{runtime_config.slug}] Dropped {dropped} old job(s) the site no longer lists")
        print(
            f"[{runtime_config.slug}] Seen jobs database: "
            f"{len(load_seen_jobs(runtime_config.slug))} entries"
        )
        return result
    except Exception as exc:
        print(f"[{slug}] Unexpected company failure: {exc}")
        return False, f"Unexpected error: {exc}"


async def _queue_new_jobs(browser, slug: str, jobs: list[dict]) -> None:
    """Add a company's new jobs to the digest queue and mark them seen."""
    if not jobs:
        return
    runtime_config = config.get_company_runtime(slug)
    if runtime_config.definition.reads_job_pages:
        try:
            await add_job_details(browser, jobs)
        except Exception as exc:
            print(f"[details] Skipped job details: {exc}")
    wanted = [job for job in jobs if not needs_too_many_years(job)]
    for job in jobs:
        if job not in wanted:
            print(f"[{slug}] Skipped, needs {job['years']}: {job['title']}")
    # Queue first, then mark seen: a run that dies in between re-finds the job
    # next run, and queue_jobs ignores a job that is already queued.
    queue_jobs(runtime_config.display_name, slug, wanted)
    mark_jobs_seen(runtime_config, jobs)
    print(f"[{slug}] Added {len(wanted)} job(s) to the digest queue")


async def _scrape_company(browser, slug: str, read_in_full: bool) -> tuple[bool, str]:
    """Scrape one company within its time limit and queue its new jobs."""
    started = time.monotonic()
    new_jobs: list[dict] = []
    try:
        ok, error = await asyncio.wait_for(
            _run_company_scrape(browser, slug, new_jobs, read_in_full), COMPANY_TIMEOUT_SECONDS
        )
    except asyncio.TimeoutError:
        print(f"[{slug}] Stopped after {COMPANY_TIMEOUT_SECONDS}s")
        return False, f"Timed out after {COMPANY_TIMEOUT_SECONDS // 60} minutes"
    # Saved company by company, so a run that is cut short keeps what it found.
    await _queue_new_jobs(browser, slug, new_jobs)
    print(f"[{slug}] Finished in {time.monotonic() - started:.0f}s")
    return ok, error


async def _report_health(health: dict, slug: str, ok: bool, error: str) -> None:
    transition = record_result(health, slug, ok, error)
    if transition is None:
        return

    try:
        company_name = config.get_company_runtime(slug).display_name
    except Exception:
        company_name = slug

    if transition == BROKEN:
        failures = health[slug]["consecutive_failures"]
        print(f"[health] {company_name} marked broken after {failures} consecutive failures")
        queue_issue(company_name, f"Broken for {failures} consecutive runs. Last error: {error}")
    else:
        print(f"[health] {company_name} recovered")
        queue_issue(company_name, "Recovered ✅")


async def run_scraper(selected_companies: list[str] | None = None) -> None:
    """Main scraper entry point."""
    start_time = time.time()
    requested_companies = config.get_selected_company_slugs(selected_companies)

    print("=" * 60)
    print("[scraper] Multi-company jobs notifier starting")
    print(f"[scraper] Companies: {', '.join(requested_companies)}")
    print("=" * 60)

    bot_ok = await verify_bot()
    if not bot_ok:
        print("[scraper] WARNING: Telegram bot verification failed. Notifications may not work.")
        if not config.TELEGRAM_BOT_TOKEN:
            print("[scraper] TELEGRAM_BOT_TOKEN is not set.")
        if not config.TELEGRAM_CHAT_ID:
            print("[scraper] TELEGRAM_CHAT_ID is not set.")

    failed_companies = []
    health = load_health()

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
        )
        try:
            for slug, in_full in workday_schedule.plan(requested_companies):
                limited = config.get_company_runtime(slug).definition.limited_requests
                if limited and not GATE.refused:
                    workday_schedule.record_try(slug, in_full)
                ok, error = await _scrape_company(browser, slug, in_full)
                stats = LAST_STATS.get(slug) or ReadStats()
                if limited and (ok or stats.pages_read >= KNOWN_PAGES_TO_STOP):
                    workday_schedule.record_read(slug)
                if limited and not ok and stats.refused:
                    if not workday_schedule.waited_too_long(slug):
                        # Not a fault: it goes first next run. Its health entry is left as it is.
                        print(f"[{slug}] Waiting for its turn next run")
                        continue
                    error = f"No successful read for over 24 hours. {error}"
                if not ok:
                    failed_companies.append(slug)
                await _report_health(health, slug, ok, error)
        finally:
            await browser.close()
            save_health(health)

    try:
        await send_digest_if_due(requested_companies)
    except Exception as exc:
        print(f"[digest] Could not send the digest: {exc}")

    elapsed = time.time() - start_time
    print(f"\n[scraper] Run completed in {elapsed:.1f}s")

    if failed_companies:
        print(f"[scraper] Failed companies: {', '.join(failed_companies)}")
        sys.exit(1)


def main() -> None:
    args = parse_args()
    asyncio.run(run_scraper(args.companies))


if __name__ == "__main__":
    main()
