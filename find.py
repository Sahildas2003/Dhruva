"""Finds jobs for the Auto Apply page: filters, days since posted, and how well each one fits the resume."""
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from urllib.parse import urlparse
import streamlit as st
from form_answers import form_link, in_us, posting_key
from job_index import open_jobs, shelf
from job_search import NON_US_PLACES, add_description, clean_html, fetch_company_jobs, get_json, location_matches
from levels import check_level_fit, find_years_required
from roles import suggest_roles
from skills import find_skills, match_resume_to_job

COUNTRIES = {"United States": None, "Anywhere": None, "India": r"india|bangalore|bengaluru|hyderabad|mumbai|pune|delhi|gurgaon|gurugram|chennai|noida",
             "United Kingdom": r"united kingdom|\buk\b|london|england|scotland|manchester", "Canada": r"canada|toronto|vancouver|montreal|ottawa|waterloo"}
KINDS = ["Full-time", "Internship", "Contract", "Part-time"]
WORKPLACES = ["Remote", "Hybrid", "On site"]
LEVELS = ["Internship", "Entry level", "Mid level", "Senior", "Lead and above"]
DATES = {"Any time": None, "Past day": 1, "Past 2 days": 2, "Past 3 days": 3, "Past week": 7, "Past month": 30}
SITES = {"greenhouse": "Greenhouse", "lever": "Lever", "ashby": "Ashby"}
FOREIGN = re.compile(r"(?<![a-z])(?:" + "|".join(re.escape(place) for place in NON_US_PLACES) + r")(?![a-z])")


def when(raw):
    # Job boards write dates in two ways: "2026-12-20T10:00:00-05:00" or a long number of milliseconds
    try:
        if str(raw).isdigit():
            return datetime.fromtimestamp(int(raw) / 1000, timezone.utc)
        day = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        return day if day.tzinfo else day.replace(tzinfo=timezone.utc)
    except (ValueError, OverflowError, OSError):
        return None


def days_old(day):
    return max(0, (datetime.now(timezone.utc) - day).days)


def is_fresh(job, now=None):
    posted = when(job.get("posted"))
    if posted is None:
        return False
    age = (now or datetime.now(timezone.utc)) - posted
    return timedelta(0) <= age < timedelta(hours=48)


def ago(job):
    # "Posted" only when the company gives a real first day. Otherwise it's honest to say "Updated"
    day, word = when(job.get("posted")), "Posted"
    if day is None:
        day, word = when(job.get("updated")), "Updated"
    if day is None:
        return ""
    days = days_old(day)
    return f"{word} today" if days == 0 else f"{word} yesterday" if days == 1 else f"{word} {days} days ago" if days < 60 else f"{word} {days // 30} months ago"


def level_of(title):
    t = title.lower()
    if re.search(r"\b(?:intern|internship|co-?op|working student)\b", t): return "Internship"
    if re.search(r"\b(?:staff|principal|distinguished|director|head|vp|vice president|chief|manager|lead)\b", t) and not re.search(r"\b(?:product|program|project|account|community|marketing|customer success) manager\b", t): return "Lead and above"
    if re.search(r"\b(?:senior|sr)\b", t): return "Senior"
    if re.search(r"\b(?:junior|jr|new grad(?:uate)?|graduate|entry[- ]level|associate|apprentice)\b", t): return "Entry level"
    return "Mid level"


def kind_of(job):
    words = f"{job.get('kind') or ''} {job['title']}".lower()
    if re.search(r"\bintern(?:s|ship|ships)?\b|\bco-?op\b", words): return "Internship"
    if re.search(r"contract|temporary|freelance|fixed.term", words): return "Contract"
    return "Part-time" if re.search(r"part.?time", words) else "Full-time"


def workplace_of(job):
    words = f"{job.get('workplace') or ''} {job['location']}".lower()
    return "Remote" if "remote" in words else "Hybrid" if "hybrid" in words else "On site"


def is_us(place):
    # "San Francisco, CA; London, UK" is open in the US too, so look at each place alone
    parts = [part for part in re.split(r"\s*(?:;|\||/|\bor\b)\s*", place) if part]
    if len(parts) > 1:
        return any(is_us(part) for part in parts)
    low = place.lower()
    if re.search(r"\b(?:us|usa|u\.s\.|united states)\b", low):
        return True
    return not FOREIGN.search(low) and (in_us(place) or low.strip() in ("remote", ""))


@st.cache_resource(show_spinner=False)
def ready_list():
    return {"time": None, "jobs": []}


def every_job():
    # All open jobs with their labels. Worked out once each time the shelf is filled again
    answers, box = open_jobs(), ready_list()
    if box["time"] != shelf()["time"] or not box["jobs"]:
        jobs = []
        for company, found, _ in answers:
            for job in found or []:
                if job["title"] and str(job["url"]).startswith("https://"):
                    jobs.append({**job, "location": job["location"] or "", "site": company["board"], "level": level_of(job["title"]), "type": kind_of(job), "where": workplace_of({**job, "location": job["location"] or ""}), "day": when(job.get("posted")) or when(job.get("updated"))})
        box["jobs"], box["time"] = jobs, shelf()["time"]
    return box["jobs"]


def fits_country(job, country):
    if country == "Anywhere":
        return True
    if country == "United States":
        return is_us(job["location"])
    return bool(re.search(COUNTRIES[country], job["location"].lower()))


def role_words(resume_text):
    # Job titles that suit this resume, for when the search box is empty
    return [word for role in suggest_roles(resume_text, top_n=5) for word in role["search_words"]]


def pick(filters, resume_text, hidden=(), applied_postings=()):
    """The jobs that pass the filters we can check without reading the whole description, best guess first."""
    words = filters["words"].lower().split()
    titles = filters.get("titles", [])
    mine = titles or (role_words(resume_text) if not words else [])
    # Generic agent titles are common in customer support and unrelated to agentic engineering.
    agent_words = {"agent", "agentic"}
    without = [word.strip().lower() for word in filters["without"].split(",") if word.strip()]
    found = []
    for job in every_job():
        title = job["title"].lower()
        text = f"{title} {job['company'].lower()} {job['description'][:6000].lower() if words else ''}"
        def role_matches(word):
            if word in agent_words and titles:
                return (bool(re.search(r"\b(?:agent|agents|agentic)\b", title))
                        and bool(re.search(r"\b(?:ai|ml|engineering|engineer|software|developer|scientist|automation|researcher)\b", title)))
            return word in title

        if job["url"] in hidden or posting_key(job) in applied_postings or (words and not all(word in text for word in words)) or (mine and not any(role_matches(word) for word in mine)):
            continue
        if any(word in f"{title} {job['company'].lower()}" for word in without) or not fits_country(job, filters["country"]):
            continue
        if any(filters[key] and job[field] not in filters[key] for key, field in (("types", "type"), ("places", "where"), ("levels", "level"), ("companies", "company"), ("sites", "site"))):
            continue
        regions = filters.get("regions") or []
        if regions and not any(location_matches(job["location"], region) for region in regions):
            continue
        most = DATES[filters["date"]]
        posted = when(job.get("posted"))
        if most and (posted is None or not timedelta(0) <= datetime.now(timezone.utc) - posted < timedelta(days=most)):
            continue
        near = 2 * all(word in title for word in words) if words else 1
        found.append((-near, days_old(job["day"]) if job["day"] else 999, job))
    found.sort(key=lambda row: row[:2])
    # The first round has one job from each company, then the second round, so one big company can't fill the page
    turn, rows = {}, []
    for near, age, job in found:
        turn[job["company"]] = turn.get(job["company"], 0) + 1
        rows.append((near, turn[job["company"]] // 3, age, job))
    rows.sort(key=lambda row: row[:3])
    return [row[3] for row in rows]


@st.cache_resource(show_spinner=False)
def read_before():
    return {}        # link -> the job with its description, shared by everyone


def with_words(jobs):
    # Reads the full description of these jobs, 16 at a time
    kept = read_before()
    if len(kept) > 6000:
        kept.clear()
    todo = [job for job in jobs if job["url"] not in kept]
    with ThreadPoolExecutor(max_workers=16) as pool:
        for job in pool.map(add_description, todo):
            if job["description"]:
                kept[job["url"]] = job
    return [kept.get(job["url"], job) for job in jobs]


def years_text(description):
    found = re.search(r"(\d{1,2})\s*(\+|-\s*\d{1,2}|to\s+\d{1,2})?\s*(?:years|yrs)", description.lower())
    if not found or not 0 < int(found[1]) <= 15:
        return None
    more = (found[2] or "").replace(" ", "").replace("to", "-")
    return f"{found[1]}{more or '+'} yrs"


@st.cache_data(ttl=3600, show_spinner=False, max_entries=5000)
def judge(resume_text, user_level, url, title, description):
    match = match_resume_to_job(resume_text, f"{title}\n{description}")
    level, fit, reason = check_level_fit({"title": title, "description": description}, user_level)
    return match, fit, reason


def judged(jobs, resume_text, user_level, filters):
    """Adds the match to each job and uses the filters that need the description. Best first."""
    results = []
    for job in with_words(jobs):
        most = DATES[filters["date"]]
        real = when(job.get("posted"))
        if most and (real is None or not timedelta(0) <= datetime.now(timezone.utc) - real < timedelta(days=most)):
            continue        # it was only updated lately, but posted long ago
        years = find_years_required(job["description"])
        if filters["years"] is not None and years is not None and years > filters["years"]:
            continue
        match, fit, reason = judge(resume_text, user_level, job["url"], job["title"], job["description"])
        results.append({"job": job, "match": match, "fit": fit, "reason": reason})
    order = {"good": 0, "stretch": 1, "not a fit": 2}
    results.sort(key=lambda r: (order[r["fit"]], r["match"]["confidence"] == "low", -r["match"]["match_percent"]))
    return results


def host(job):
    form = form_link(job)
    return urlparse(form or job["url"]).netloc


def job_from_link(link):
    """Reads one job from a pasted link. Returns (job, problem)."""
    link = link.strip()
    form = form_link({"url": link})
    if not form:
        return None, "Dhruva can read links from Greenhouse, Lever and Ashby. This link is from another site, so please apply there yourself."
    if "greenhouse.io" in form:
        token, number = re.search(r"for=([\w-]+)&token=(\d+)", form).groups()
        details = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs/{number}"
        data, error = get_json(details)
        if error:
            return None, "This job could not be found. It may be closed."
        return {"company": data.get("company_name") or token.title(), "title": data.get("title", ""), "location": (data.get("location") or {}).get("name", ""), "url": link, "details_url": details,
                "description": clean_html(data.get("content", "")), "posted": data.get("first_published") or "", "updated": data.get("updated_at") or "", "site": "greenhouse"}, None
    board, token, number = re.match(r"https://jobs(?:\.eu)?\.(lever|ashbyhq)\.\w+/([^/]+)/([\w-]{36})", form).groups()
    board = "ashby" if board == "ashbyhq" else board
    _, jobs, error = fetch_company_jobs({"name": token.replace("-", " ").title(), "board": board, "token": token})
    for job in jobs or []:
        if number in job["url"]:
            return {**job, "site": board}, None
    return None, "This job could not be found. It may be closed."


def top_skills(match, description, most=3):
    # Skills this job asks for: the ones on the resume first
    return (match["found_in_resume"] + match["missing_from_resume"])[:most], max(0, len(find_skills(description)) - most)
