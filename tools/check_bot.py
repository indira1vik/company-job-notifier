#!/usr/bin/env python3
"""
End-to-end check of the live bot. Reads only; changes nothing (unless --send-test).

It looks at what the bot did on GitHub and checks each part:
  1. Schedule   cron-job.org starts a run every hour (gaps between runs)
  2. Runs       recent runs finished, and how long they took
  3. Companies  which companies failed last time, Workday turns
  4. Links      the newest saved job of every company still opens
  5. Titles     how many saved jobs match your wanted titles (core/filters.py)
  6. Digest     the last digest went out on time; what is waiting for the next one
  7. Telegram   the bot token and chat ID work (only with a token on this PC)

Usage (from the project folder):
    python tools/check_bot.py
    python tools/check_bot.py --repo owner/name --every 60
    python tools/check_bot.py --send-test     # also sends a short test message to Telegram

The repo must be public, or set GITHUB_TOKEN. Exits with 1 if any check fails.
"""

import argparse
import asyncio
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import httpx

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from companies import list_companies  # noqa: E402
from core import config, digest, health, notifier, workday_schedule  # noqa: E402
from core.state import load_seen_jobs, passes_title_filters  # noqa: E402

TZ = ZoneInfo(config.ALERT_TIMEZONE)
API = "https://api.github.com"
BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
STALE_COMPANY_DAYS = 14
WORKDAY_MAX_HOURS = 24

results = {"OK": 0, "WARN": 0, "FAIL": 0}


def report(level: str, text: str) -> None:
    if level in results:
        results[level] += 1
    print(f"   {level:<5} {text}")


def section(title: str) -> None:
    print(f"\n{title}")


def local(dt: datetime) -> str:
    return dt.astimezone(TZ).strftime("%a %I:%M %p").replace(" 0", " ")


def ago(dt: datetime, now: datetime) -> str:
    minutes = int((now - dt).total_seconds() // 60)
    if minutes < 120:
        return f"{minutes} min ago"
    if minutes < 48 * 60:
        return f"{minutes // 60} h ago"
    return f"{minutes // 1440} days ago"


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def repo_from_git() -> str:
    try:
        url = subprocess.run(
            ["git", "remote", "get-url", "origin"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""
    match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", url)
    return match.group(1) if match else ""


def github_client() -> httpx.Client:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "job-bot-check"}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    return httpx.Client(base_url=API, headers=headers, timeout=30, follow_redirects=True)


def download_state(gh: httpx.Client, repo: str, folder: str) -> int:
    """Copy the repo's seen_jobs/ (what the bot saved on GitHub) into folder."""
    listing = gh.get(f"/repos/{repo}/contents/seen_jobs")
    listing.raise_for_status()
    files = [item for item in listing.json() if item["name"].endswith(".json")]
    with httpx.Client(timeout=60, follow_redirects=True) as raw:
        for item in files:
            response = raw.get(item["download_url"])
            response.raise_for_status()
            with open(os.path.join(folder, item["name"]), "wb") as handle:
                handle.write(response.content)
    return len(files)


def check_schedule_and_runs(gh: httpx.Client, repo: str, every: int, now: datetime) -> None:
    response = gh.get(f"/repos/{repo}/actions/workflows/scrape.yml/runs", params={"per_page": 60})
    response.raise_for_status()
    runs = response.json()["workflow_runs"]

    section("1. Schedule (cron-job.org starts a run)")
    starts = sorted(parse_time(r["run_started_at"] or r["created_at"]) for r in runs)
    if not starts:
        report("FAIL", "No runs at all yet")
        return
    last = starts[-1]
    since_last = (now - last).total_seconds() / 60
    level = "OK" if since_last <= every + 20 else ("WARN" if since_last <= 2 * every + 15 else "FAIL")
    report(level, f"Last run started {ago(last, now)} ({local(last)}); expected every {every} min")
    day = [s for s in starts if s >= now - timedelta(hours=24)]
    if len(day) >= 2:
        gaps = [(b - a).total_seconds() / 60 for a, b in zip(day, day[1:])]
        longest = max(gaps)
        expected = int(24 * 60 / every)
        level = "OK" if longest <= every * 1.5 else "WARN"
        if starts[0] > now - timedelta(hours=24):
            expected = int((now - starts[0]).total_seconds() / 60 / every) + 1
        if len(day) < 0.75 * expected:
            level = "WARN"
        report(level, f"{len(day)} runs in the last 24 h (about {expected} expected); longest gap {longest:.0f} min")
        if level == "WARN":
            i = gaps.index(longest)
            print(f"         The gap was {local(day[i])} to {local(day[i + 1])}. Check the cron-job.org history.")
    else:
        report("WARN", f"Only {len(day)} run(s) in the last 24 h; is the cron job enabled?")

    section("2. Runs (GitHub Actions)")
    running = [r for r in runs if r["status"] != "completed"]
    if running:
        report("OK", f"A run is going on now (started {ago(parse_time(running[0]['run_started_at']), now)})")
    done = [r for r in runs if r["status"] == "completed"][:12]
    if not done:
        report("WARN", "No finished run yet")
        return
    failed = [r for r in done if r["conclusion"] != "success"]
    minutes = sorted(
        (parse_time(r["updated_at"]) - parse_time(r["run_started_at"])).total_seconds() / 60 for r in done
    )
    typical = minutes[len(minutes) // 2]
    if failed:
        report("FAIL", f"{len(failed)} of the last {len(done)} runs did not succeed. Newest: {failed[0]['html_url']}")
    else:
        report("OK", f"The last {len(done)} runs all succeeded")
    report("OK" if minutes[-1] < 45 else "WARN", f"Runs take about {typical:.0f} min (longest {minutes[-1]:.0f} min; limit 50)")

    commits = gh.get(f"/repos/{repo}/commits", params={"path": "seen_jobs", "per_page": 1}).json()
    if commits:
        saved = parse_time(commits[0]["commit"]["committer"]["date"])
        level = "OK" if (now - saved) <= timedelta(minutes=every * 3) else "WARN"
        report(level, f"Saved state last committed {ago(saved, now)}")


def check_companies(now: datetime) -> dict[str, dict]:
    section("3. Companies (from the last runs)")
    slugs = list_companies()
    company_health = health.load_health()
    failing = {s: e for s, e in company_health.items() if s in slugs}
    for slug, entry in sorted(failing.items()):
        level = "FAIL" if entry.get("status") == health.BROKEN else "WARN"
        error = str(entry.get("last_error", "")).splitlines()[0][:110]
        report(level, f"{slug}: failed {entry.get('consecutive_failures', '?')} run(s) in a row: {error}")
    seen = {slug: load_seen_jobs(slug) for slug in slugs}
    limited = [slug for slug in slugs if config.get_company_runtime(slug).definition.limited_requests]
    never = [slug for slug in slugs if not seen[slug] and slug not in limited]
    empty_ok = [slug for slug in never if config.get_company_runtime(slug).definition.allow_empty_results]
    if empty_ok:
        print(f"   NOTE  No saved jobs, but these sites can have no openings: {', '.join(empty_ok)}")
    never = [slug for slug in never if slug not in empty_ok]
    if never:
        report("WARN", f"Never read yet (no saved jobs): {', '.join(never)}")
    others = [slug for slug in slugs if slug not in limited]
    others_ok = [slug for slug in others if slug not in failing and slug not in never]
    report("OK", f"{len(others_ok)} of {len(others)} non-Workday companies were read fine last time")

    # Workday hosts behind Cloudflare (limited_requests) take turns and may be refused.
    turns = workday_schedule._load()
    read = [slug for slug in limited if seen[slug]]
    unread = [slug for slug in limited if not seen[slug]]
    report("OK" if not unread else "WARN", f"{len(read)} of {len(limited)} Workday companies have saved jobs")
    if unread:
        print(f"         Not read yet: {', '.join(unread)}")
    refused = sorted(
        (entry["last_try"], slug)
        for slug, entry in turns.items()
        if entry.get("last_try") and entry["last_try"] > entry.get("last_read", "")
    )
    if refused:
        when, slug = refused[-1]
        report("WARN", f"Workday refused its last try ({slug}, {local(parse_time(when))}); it waits for a later run")
    late = [
        slug for slug in read
        if now - parse_time(turns.get(slug, {}).get("last_read") or "2000-01-01T00:00:00+00:00")
        > timedelta(hours=WORKDAY_MAX_HOURS)
    ]
    if late:
        report("WARN", f"Workday companies not read in {WORKDAY_MAX_HOURS} h: {', '.join(late)}")

    stale = []
    for slug, jobs in seen.items():
        times = [j.get("first_seen") for j in jobs.values() if isinstance(j, dict) and j.get("first_seen")]
        if times and now - datetime.fromtimestamp(max(times), timezone.utc) > timedelta(days=STALE_COMPANY_DAYS):
            stale.append(slug)
    if stale:
        report("WARN", f"No new job (of any title) in {STALE_COMPANY_DAYS} days, worth a look: {', '.join(stale)}")
    return seen


async def check_links(seen: dict[str, dict]) -> None:
    section("4. Links (the newest saved job of each company)")
    picks = []
    for slug, jobs in seen.items():
        entries = [j for j in jobs.values() if isinstance(j, dict) and j.get("url")]
        if entries:
            newest = max(entries, key=lambda j: j.get("first_seen") or 0)
            picks.append((slug, newest))
    gate = asyncio.Semaphore(8)
    async with httpx.AsyncClient(
        timeout=25, follow_redirects=True, headers={"User-Agent": BROWSER_UA}
    ) as client:

        async def probe(slug: str, job: dict):
            async with gate:
                try:
                    response = await client.get(job["url"])
                    return slug, job, response.status_code, ""
                except httpx.HTTPError as exc:
                    return slug, job, 0, type(exc).__name__

        outcomes = await asyncio.gather(*(probe(slug, job) for slug, job in picks))
    good = [o for o in outcomes if 200 <= o[2] < 300]
    for slug, job, status, error in sorted(o for o in outcomes if not 200 <= o[2] < 300):
        if status in (404, 410):
            level, why = "FAIL", f"page not found ({status})"
        elif status in (400, 401, 403, 429, 503) or error:
            level, why = "WARN", f"site refused an automated check ({status or error}); open it by hand"
        else:
            level, why = "WARN", f"status {status}"
        report(level, f"{slug}: {why}: {job['url']}")
    report("OK", f"{len(good)} of {len(picks)} job links opened")


def check_titles(seen: dict[str, dict], now: datetime) -> None:
    section("5. Titles (your wanted titles, core/filters.py)")
    week_ago = (now - timedelta(days=7)).timestamp()
    matching, recent = [], []
    for slug, jobs in seen.items():
        runtime = config.get_company_runtime(slug)
        for job in jobs.values():
            if isinstance(job, dict) and passes_title_filters(job.get("title", ""), runtime):
                matching.append((job.get("first_seen") or 0, runtime.display_name, job.get("title", "")))
                if (job.get("first_seen") or 0) >= week_ago:
                    recent.append(slug)
    total = sum(len(jobs) for jobs in seen.values())
    report("OK" if matching else "WARN", f"{len(matching)} of {total} saved jobs match your titles")
    report("OK", f"{len(recent)} matching jobs were first seen in the last 7 days (about what to expect per week)")
    for _, company, title in sorted(matching, reverse=True)[:8]:
        print(f"         e.g. {company}: {title}")


def check_digest(now: datetime) -> None:
    section("6. Digest")
    queue = digest.load_queue()
    hours = ", ".join(datetime(2000, 1, 1, h).strftime("%I %p").lstrip("0") for h in config.DIGEST_HOURS)
    print(f"         Digest times: {hours} ({config.ALERT_TIMEZONE})")
    local_now = now.astimezone(TZ)
    slot = digest._current_slot(local_now)
    last = queue.get("last_sent") or "never"
    if not slot:
        report("OK", f"No digest is due yet today (last one: {last})")
    elif last >= slot:
        report("OK", f"The {slot[-2:]}:00 digest went out (last sent slot: {last})")
    else:
        due = datetime.fromisoformat(slot).replace(tzinfo=TZ)
        late = (local_now - due).total_seconds() / 60
        level = "OK" if late <= 75 else "FAIL"
        report(level, f"The {slot[-2:]}:00 digest is due ({late:.0f} min ago); the next run sends it")
    report("OK", f"Waiting for the next digest: {len(queue['jobs'])} job(s), {len(queue['issues'])} issue(s)")
    for entry in queue["jobs"][:8]:
        print(f"         {entry['company']}: {entry['job'].get('title', '')}")


async def check_telegram(send_test: bool) -> None:
    section("7. Telegram")
    if not config.TELEGRAM_BOT_TOKEN:
        print("   SKIP  No TELEGRAM_BOT_TOKEN on this PC. Put it in a .env file to check it here;")
        print("         a digest marked as sent above already proves it works on GitHub.")
        return
    if not await notifier.verify_bot():
        report("FAIL", "The bot token was rejected")
        return
    async with httpx.AsyncClient(timeout=15) as client:
        me = (await client.get(f"{notifier.TELEGRAM_API}/getMe")).json()["result"]
        report("OK", f"Bot token works (@{me.get('username')})")
        chat = await client.get(f"{notifier.TELEGRAM_API}/getChat", params={"chat_id": config.TELEGRAM_CHAT_ID})
        if chat.status_code == 200 and chat.json().get("ok"):
            report("OK", "Chat ID found; the bot can reach the chat")
        else:
            report("FAIL", "Chat ID not found: wrong ID, or you have not pressed Start in the bot's chat")
            return
    if send_test:
        sent = await notifier.send_plain("Test from tools/check_bot.py: the bot can message you.")
        report("OK" if sent else "FAIL", "Test message sent" if sent else "Test message failed")


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", default="", help="owner/name (default: this folder's git origin)")
    parser.add_argument("--every", type=int, default=60, help="minutes between cron starts (default 60)")
    parser.add_argument("--send-test", action="store_true", help="send a test message to Telegram")
    parser.add_argument("--skip-links", action="store_true", help="do not open job links")
    args = parser.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    repo = args.repo or repo_from_git()
    if not repo:
        print("Could not tell the repo; pass --repo owner/name")
        return 2
    now = datetime.now(timezone.utc)
    print(f"Checking {repo} at {local(now)} ({config.ALERT_TIMEZONE})")

    with github_client() as gh, tempfile.TemporaryDirectory() as folder:
        try:
            check_schedule_and_runs(gh, repo, args.every, now)
            count = download_state(gh, repo, folder)
        except httpx.HTTPStatusError as exc:
            print(f"GitHub said {exc.response.status_code} for {exc.request.url}.")
            print("Is the repo name right? For a private repo, set GITHUB_TOKEN.")
            return 2
        # Read the state the bot saved on GitHub, not this PC's copy.
        config.SEEN_JOBS_DIR = folder
        health.HEALTH_FILE = os.path.join(folder, "_health.json")
        print(f"\n(Read {count} state files from GitHub)")
        seen = check_companies(now)
        if not args.skip_links:
            await check_links(seen)
        check_titles(seen, now)
        check_digest(now)
    await check_telegram(args.send_test)

    print(f"\nResult: {results['OK']} OK, {results['WARN']} WARN, {results['FAIL']} FAIL")
    return 1 if results["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
