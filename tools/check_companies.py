#!/usr/bin/env python3
"""
Check that each company's jobs are extracted properly. Reads the live sites only:
saved jobs, the digest queue and Telegram are not touched.

    python tools/check_companies.py                      # every company
    python tools/check_companies.py --company meta,apple
    python tools/check_companies.py --company meta --show 5   # plus sample jobs to compare by eye

For each company it compares the jobs extracted with the total the site reports, counts
jobs with missing fields, and counts how many are already saved:
  OK       the whole list was read and nothing looks off
  WARN     worth a look (see the note)
  FAIL     nothing was read, or only part of the list
  REFUSED  Workday declined the request; try again later
"""

import argparse
import asyncio
import contextlib
import io
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.async_api import async_playwright  # noqa: E402

from core import config  # noqa: E402
from companies import list_companies  # noqa: E402
from core.runner import LAST_ERRORS, LAST_STATS, ReadStats, collect_jobs  # noqa: E402
from core.state import job_key, load_seen_jobs, passes_title_filters  # noqa: E402

TIMEOUT_SECONDS = 600
# Sites change while they are read, so a few jobs may go missing between pages.
MIN_SHARE_OF_TOTAL = 0.95


def judge(jobs: list[dict], stats: ReadStats, error: str, known: int, saved: int, filtered_locally: bool):
    """Returns (verdict, notes) for one company's read."""
    if stats.refused:
        return "REFUSED", [error]
    if error:
        return "FAIL", [error]
    if not jobs:
        return "WARN", ["the site lists no jobs; check its careers page by hand"]

    notes = []
    verdict = "OK"
    if not stats.complete:
        verdict = "FAIL"
        notes.append(f"read {stats.pages_read} of {stats.site_pages} pages")
    if stats.site_total and not filtered_locally and len(jobs) < MIN_SHARE_OF_TOTAL * stats.site_total:
        verdict = "FAIL"
        notes.append(f"only {len(jobs)} of {stats.site_total} jobs extracted")
    for field in ("title", "url", "location"):
        missing = sum(not job.get(field) for job in jobs)
        if missing > 0.05 * len(jobs):
            verdict = "WARN" if verdict == "OK" else verdict
            notes.append(f"{missing} without {field}")
    if saved and known < 0.5 * len(jobs):
        verdict = "WARN" if verdict == "OK" else verdict
        notes.append("most are not saved yet: new source, changed IDs, or jobs missed so far")
    return verdict, notes


async def check(browser, slug: str, show: int) -> str:
    runtime_config = config.get_company_runtime(slug)
    started = time.monotonic()
    log = io.StringIO()
    jobs: list[dict] = []
    try:
        with contextlib.redirect_stdout(log):
            pages = max(runtime_config.max_pages, runtime_config.full_scrape_max_pages)
            jobs = await asyncio.wait_for(collect_jobs(browser, runtime_config, pages), TIMEOUT_SECONDS)
        error = LAST_ERRORS.get(slug, "")
    except Exception as exc:
        error = f"{exc.__class__.__name__}: {exc}"
    stats = LAST_STATS.get(slug) or ReadStats()
    saved = load_seen_jobs(slug)
    known = sum(job_key(job) in saved for job in jobs)
    matching = sum(passes_title_filters(job.get("title", ""), runtime_config) for job in jobs)
    definition = runtime_config.definition
    filtered_locally = definition.filters_locally or not definition.stop_on_empty_page
    verdict, notes = judge(jobs, stats, error, known, len(saved), filtered_locally)
    print(
        f"{verdict:8}{slug:15}{len(jobs):7}{stats.site_total or '-':>7}{matching:9}{known:7}"
        f"{time.monotonic() - started:7.0f}s  {' '.join('; '.join(notes).split())[:160]}",
        flush=True,
    )
    for job in jobs[:show]:
        print(f"            {job['title']} | {job.get('location')} | {job.get('posted') or 'no date'} | {job.get('url')}")
    return verdict


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--company", action="append", help="Slugs, comma-separated (default: all).")
    parser.add_argument("--show", type=int, default=0, help="Sample jobs to print per company.")
    args = parser.parse_args()
    slugs = config.get_selected_company_slugs(args.company or [",".join(list_companies())])

    print(f"{'':8}{'company':15}{'found':>7}{'site':>7}{'matching':>9}{'saved':>7}{'time':>8}  notes")
    verdicts = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
        try:
            for slug in slugs:
                verdicts.append(await check(browser, slug, args.show))
        finally:
            await browser.close()
    print(", ".join(f"{verdicts.count(name)} {name}" for name in ("OK", "WARN", "FAIL", "REFUSED")))
    return 1 if "FAIL" in verdicts else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
