"""
Read extra details (pay range, years of experience, work arrangement) from job pages.

Only the jobs a run is about to alert on are opened, each once, with a short timeout.
Anything that cannot be read is left out of the message; it never blocks an alert.
"""

import asyncio
import re
import time
from urllib.parse import urlsplit

from core import filters

# Stop opening pages after this long, so a slow site cannot delay a run's message.
TIME_BUDGET_SECONDS = 150
PAGE_TIMEOUT_MS = 20000
MAX_JOBS_PER_RUN = 40
# Some sites show only their menu at first. Shorter text than this is read again, once a second.
LOADED_TEXT_LENGTH = 3000
MAX_TEXT_READS = 7
# These sites do not allow bots. Their jobs can still come from Simplify's list, without details.
NO_BOTS_SITES = ("tesla.com", "fidelity.com", "walmart.com", "linkedin.com", "carvana.com")

_AMOUNT = r"(\d{2,3}(?:,\d{3})+|\d{2,3}(?:\.\d+)?\s?[kK])(?:\.\d{2})?"
_SALARY_RE = re.compile(rf"\$\s?{_AMOUNT}\s*(?:USD\s*)?(?:-|–|—|to)\s*(?:USD\s*)?\$?\s?{_AMOUNT}")
# Years of experience, e.g. "5+ years", "3-5 yrs", "five (5) years", "5 or more years".
_NUMBER_WORDS = {
    word: number
    for number, word in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), start=1)
}
_NUMBER = r"(\d{1,2}|" + "|".join(_NUMBER_WORDS) + r")\)?"
_YEARS_RE = re.compile(
    rf"(?<![\w.,/$]){_NUMBER}\s*\+?\s*(?:(?:-|–|—|to)\s*{_NUMBER}\s*\+?\s*)?(?:or more|or greater|plus)?\s*(?:years?|yrs?)\b",
    re.I,
)
# Years that are not a requirement: "first five years of employment", "our 20 years of ...", "18 years of age".
_NOT_REQUIRED_BEFORE = re.compile(
    r"(?:\b(?:first|every|last|past|next|within|previous)\s+(?:the\s+)?|\b(?:our|we have|we.ve|we bring|founded|company)\b.{0,50})$",
    re.I,
)
_NOT_REQUIRED_AFTER = re.compile(r"^\W*(?:of\s+)?(?:age|old|or older|employment|service|ago|thereafter)\b", re.I)
_EXPERIENCE_RE = re.compile(r"\bexperience|\bindustry\b", re.I)
_EXPERIENCE_WORK_RE = re.compile(
    r"^\W*(?:(?:of|in|as|with|an?)\s+)*(?:[\w/-]+\s+){0,2}(?:software|engineer|develop|build|program|product|data|"
    r"coding|technical|professional|hands-on|working|work\b|embedded|design|test)",
    re.I,
)
_MONTHS_RE = re.compile(r"\b(\d{2,3})\s+months(?=\s+of\b.{0,40}experience)", re.I)
# A line above a bare "5-7 Years": "Relevant Work Experience", or Oracle's "Years" field.
_YEARS_HEADING_RE = re.compile(r"\bexperience\b|^years\W*$", re.I)
_PREFERRED_RE = re.compile(r"\b(?:preferred|desired|ideally|nice[- ]to[- ]have|a plus|bonus)\b", re.I)
_PREFERRED_HEADING_RE = re.compile(
    r"^\W*(?:preferred|desired|nice[- ]to[- ]haves?|good to have|bonus)\b(?:\s+(?:\w+\s+){0,2}"
    r"(?:qualifications?|skills?|experience|requirements?|points?))?\W*$",
    re.I,
)
_REQUIRED_HEADING_RE = re.compile(
    r"^\W*(?:(?:the|minimum|basic|required|key|job|your|our)\s+){0,2}(?:qualifications?|requirements?|skills?|"
    r"responsibilities|must[- ]haves?|what you.ll (?:need|do|bring))\W*$",
    re.I,
)
_QUALIFICATIONS_RE = re.compile(r"\b((?:preferred|desired|minimum|basic|required) qualifications)\b\s*:?", re.I)
# Other postings listed under the job, with their own years.
_OTHER_JOBS_RE = re.compile(r"^\W*(?:similar|related|recommended|other|more) (?:jobs|roles|positions|openings)\W*$", re.I | re.M)
_ALTERNATIVE_RE = re.compile(r"\balternatively\b|\bin the alternative\b|\bwill accept\b", re.I)
_DEGREE_RE = re.compile(r"\b(?:degree|bachelor|master|ph\.?d|bs|ms)\b", re.I)


def _amount_to_dollars(text: str) -> float:
    text = text.replace(",", "").replace(" ", "").lower()
    return float(text[:-1]) * 1000 if text.endswith("k") else float(text)


def extract_salary(text: str) -> str:
    """Annual US pay range, e.g. "$150K–$210K" (widest range when several are listed)."""
    lows, highs = [], []
    for low, high in _SALARY_RE.findall(text):
        low_dollars, high_dollars = _amount_to_dollars(low), _amount_to_dollars(high)
        # Skip hourly rates and anything that is not a plausible yearly salary range.
        if 20000 <= low_dollars <= high_dollars <= 2000000:
            lows.append(low_dollars)
            highs.append(high_dollars)
    if not lows:
        return ""
    return f"${round(min(lows) / 1000)}K–${round(max(highs) / 1000)}K"


def _number(text: str) -> int:
    return _NUMBER_WORDS.get(text.lower()) or int(text)


def _years_in(sentence: str) -> tuple[int, int] | None:
    """The (low, high) years a sentence asks for; high is 0 for "5+". None when it asks for none."""
    options: list[tuple[int, int]] = []  # alternatives joined by "or": the lowest is enough
    previous_end = 0
    for match in _YEARS_RE.finditer(sentence):
        before, after = sentence[: match.start()], sentence[match.end():]
        if _NOT_REQUIRED_BEFORE.search(before) or _NOT_REQUIRED_AFTER.search(after):
            continue
        if not (_EXPERIENCE_RE.search(sentence) or _EXPERIENCE_WORK_RE.search(after)):
            continue
        low, high = _number(match.group(1)), _number(match.group(2)) if match.group(2) else 0
        if low > 20 or (low == 0 and not high):
            continue
        years = (low, high if low < high <= 25 else 0)
        between = sentence[previous_end: match.start()]
        if not options:
            # "Degree in Statistics, or at least 4+ years": the degree is enough.
            if _DEGREE_RE.search(between) and re.search(r"\bor\s+(?:at least\s+|a minimum of\s+)?$", between, re.I):
                return None
            options.append(years)
        elif re.search(r"\bor\b", between, re.I):
            options.append(years)
        else:
            options[-1] = max(options[-1], years)
        previous_end = match.end()
    return min(options) if options else None


def extract_years(text: str) -> str:
    """
    Years of experience the job needs, e.g. "5+ yrs" or "3–5 yrs"; "5+ yrs preferred" when
    they are only preferred; "" when the posting does not say. When several are needed
    ("7+ years, including 2+ in AI") the highest counts.
    """
    text = _MONTHS_RE.sub(lambda m: f"{int(m.group(1)) // 12} years" if int(m.group(1)) >= 12 else m.group(0), text)
    text = _QUALIFICATIONS_RE.sub(r"\n\1\n", text)
    other_jobs = _OTHER_JOBS_RE.search(text)
    if other_jobs and _YEARS_RE.search(text[: other_jobs.start()]):
        text = text[: other_jobs.start()]

    required, alternatives, preferred = [], [], []
    in_preferred = False
    heading = ""
    for line in filter(None, (line.strip() for line in text.splitlines())):
        if _PREFERRED_HEADING_RE.match(line):
            in_preferred = True
        elif _REQUIRED_HEADING_RE.match(line):
            in_preferred = False
        if _YEARS_RE.fullmatch(line) and _YEARS_HEADING_RE.search(heading):
            line = f"Experience: {line}"
        for sentence in re.split(r"(?<=[.;])\s+(?=[A-Z])", line):
            years = _years_in(sentence)
            if not years:
                continue
            if in_preferred or _PREFERRED_RE.search(sentence):
                preferred.append(years)
            elif _ALTERNATIVE_RE.search(sentence):
                alternatives.append(years)
            else:
                required.append(years)
        heading = line if len(line) < 60 else ""
    # All requirements must be met; an alternative replaces them.
    needed = min(([max(required)] if required else []) + alternatives, default=None)
    if not needed and not preferred:
        return ""
    low, high = needed or max(preferred)
    shown = f"{low}–{high} yrs" if high else f"{low}+ yrs"
    return shown if needed else f"{shown} preferred"


def needs_too_many_years(job: dict) -> bool:
    """True when the job asks for more than MAX_YEARS_EXPERIENCE. Unknown or only preferred years pass."""
    match = re.fullmatch(r"(\d+)(?:\+|–\d+) yrs", job.get("years") or "")
    return bool(match) and filters.MAX_YEARS_EXPERIENCE is not None and int(match.group(1)) > filters.MAX_YEARS_EXPERIENCE


def extract_work_type(text: str, location: str = "", title: str = "") -> str:
    """Remote, Hybrid or Onsite when the posting says so."""
    if re.search(r"\bremote\b", f"{location} {title}", re.I):
        return "Remote"
    lowered = text.lower()
    if re.search(r"\bhybrid\b", lowered):
        return "Hybrid"
    if re.search(r"\b(fully remote|remote[- ]first|remote eligible|remote position|this role is remote|work from home)\b", lowered):
        return "Remote"
    if re.search(r"\b(on-?site|in-office|in office)\b", lowered):
        return "Onsite"
    return ""


async def _page_text(context, url: str) -> str:
    page = await context.new_page()
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=PAGE_TIMEOUT_MS)
        try:
            await page.wait_for_load_state("networkidle", timeout=8000)
        except Exception:
            pass
        text = await page.inner_text("body", timeout=5000)
        for _ in range(MAX_TEXT_READS - 1):
            if len(text) >= LOADED_TEXT_LENGTH:
                break
            await asyncio.sleep(1)
            text = await page.inner_text("body", timeout=5000)
        return text
    finally:
        await page.close()


async def add_job_details(browser, jobs: list[dict]) -> None:
    """Fill salary, years and work_type on each job (in place) from its page."""
    deadline = time.monotonic() + TIME_BUDGET_SECONDS
    context = await browser.new_context(
        user_agent=(
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
        )
    )
    try:
        for job in jobs[:MAX_JOBS_PER_RUN]:
            if time.monotonic() > deadline:
                print("[details] Time budget used up; remaining jobs are sent without details")
                break
            url = job.get("url")
            host = urlsplit(url or "").hostname or ""
            if not host or any(host == site or host.endswith("." + site) for site in NO_BOTS_SITES):
                continue
            try:
                text = await asyncio.wait_for(_page_text(context, url), PAGE_TIMEOUT_MS / 1000 + 15)
            except Exception as exc:
                print(f"[details] Could not read {url}: {exc.__class__.__name__}")
                continue
            job["salary"] = extract_salary(text)
            job["years"] = extract_years(text)
            job["work_type"] = extract_work_type(text, job.get("location", ""), job.get("title", ""))
    finally:
        await context.close()
