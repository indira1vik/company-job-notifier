"""
Takes turns between companies whose host allows few requests (limited_requests).

Those hosts (Workday behind Cloudflare) refuse a machine that asks for every page of
every company, so each run:
- reads each such company's newest pages only, stopping once they hold only saved jobs;
- at the end reads one of them in full, the one whose turn is longest ago, to catch
  jobs that went live with an old post date;
- starts with the companies tried longest ago, so none is always last in line and one that
  keeps being refused cannot block the others.
Turns are kept in seen_jobs/_workday.json.
"""

import json
import os
from datetime import datetime, timedelta, timezone

from core import config

# A company refused for longer than this counts as failing; before that it only waits its turn.
MAX_WAIT = timedelta(hours=24)


def _file() -> str:
    return os.path.join(config.SEEN_JOBS_DIR, "_workday.json")


def _load() -> dict[str, dict[str, str]]:
    try:
        with open(_file(), encoding="utf-8") as handle:
            data = json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _record(slug: str, field: str) -> None:
    turns = _load()
    turns.setdefault(slug, {})[field] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    os.makedirs(config.SEEN_JOBS_DIR, exist_ok=True)
    with open(_file(), "w", encoding="utf-8") as handle:
        json.dump(turns, handle, indent=2, sort_keys=True)
        handle.write("\n")


def plan(slugs: list[str]) -> list[tuple[str, bool]]:
    """
    The run's reads in order, as (company, read in full).

    Limited companies keep the places they share in the list but fill them in order of
    who was tried longest ago. One of them is then read again, in full, at the very end,
    where using up the host's patience costs the others nothing.
    """
    limited = [slug for slug in slugs if config.get_company_runtime(slug).definition.limited_requests]
    if not limited:
        return [(slug, True) for slug in slugs]
    turns = _load()
    queue = iter(sorted(limited, key=lambda slug: turns.get(slug, {}).get("last_try", "")))
    reads = [(next(queue), False) if slug in limited else (slug, True) for slug in slugs]
    return reads + [(min(limited, key=lambda slug: turns.get(slug, {}).get("last_full_try", "")), True)]


def record_try(slug: str, full: bool) -> None:
    """Counted even if the read is refused or cut short, so the next run starts with others."""
    _record(slug, "last_full_try" if full else "last_try")


def record_read(slug: str) -> None:
    _record(slug, "last_read")


def waited_too_long(slug: str) -> bool:
    """True if a refused company has gone MAX_WAIT without a read (counted from its first refusal)."""
    entry = _load().get(slug, {})
    since = entry.get("last_read") or entry.get("waiting_since")
    if not since:
        # Never read yet: start the clock now. Kept apart from last_read, which means a real read.
        _record(slug, "waiting_since")
        return False
    return datetime.now(timezone.utc) - datetime.fromisoformat(since) > MAX_WAIT
