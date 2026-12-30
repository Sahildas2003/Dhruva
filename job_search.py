from datetime import datetime, timezone, timedelta
import re
import html
import requests
from concurrent.futures import ThreadPoolExecutor
from companies import COMPANIES

# Places outside the US. "Remote" jobs that mention these are for other countries.
NON_US_PLACES = [
    "canada", "toronto", "vancouver", "montreal", "mexico", "brazil", "argentina", "colombia", "chile",
    "uk", "united kingdom", "london", "ireland", "dublin", "germany", "berlin", "munich", "france", "paris",
    "netherlands", "amsterdam", "spain", "madrid", "barcelona", "portugal", "lisbon", "poland", "warsaw",
    "sweden", "stockholm", "switzerland", "zurich", "italy", "india", "bangalore", "bengaluru", "hyderabad",
    "mumbai", "pune", "japan", "tokyo", "korea", "seoul", "singapore", "australia", "sydney", "melbourne",
    "china", "israel", "tel aviv", "philippines", "emea", "apac", "latam", "europe",
]


def clean_html(raw):
    text = html.unescape(raw or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def get_json(url, params=None):
    try:
        response = requests.get(url, params=params, timeout=20)
    except requests.RequestException:
        return None, "couldn't reach the job board (internet problem?)"

    if response.status_code == 404:
        return None, "board not found (wrong name?)"
    if response.status_code != 200:
        return None, f"error {response.status_code}"

    try:
        return response.json(), None
    except ValueError:
        return None, "the job board sent something that isn't JSON"


# ---------- One reader per board system ----------
def fetch_greenhouse(company):
    # Only titles and places here. The long descriptions come later, just for the jobs that match
    url = f"https://boards-api.greenhouse.io/v1/boards/{company['token']}/jobs"
    data, error = get_json(url)
    if error:
        return None, error

    jobs = []
    for job in data.get("jobs", []):
        jobs.append({
            "company": company["name"],
            "title": job.get("title", ""),
            "location": (job.get("location") or {}).get("name", ""),
            "url": job.get("absolute_url", ""),
            "updated": job.get("updated_at", ""),
            "posted": job.get("first_published") or "",
            "description": "",
            "details_url": f"{url}/{job.get('id')}",
        })
    return jobs, None


def fetch_lever(company):
    url = f"https://api.lever.co/v0/postings/{company['token']}"
    data, error = get_json(url, {"mode": "json"})
    if error:
        return None, error
    if not isinstance(data, list):
        return None, "unexpected answer from Lever"

    jobs = []
    for job in data:
        parts = [job.get("descriptionPlain", "")]
        for section in job.get("lists", []):
            parts.append(section.get("text", ""))
            parts.append(clean_html(section.get("content", "")))
        parts.append(job.get("additionalPlain", ""))

        jobs.append({
            "company": company["name"],
            "title": job.get("text", ""),
            "location": (job.get("categories") or {}).get("location", ""),
            "url": job.get("hostedUrl", ""),
            "updated": str(job.get("createdAt", "")),
            "posted": str(job.get("createdAt", "")),
            "kind": (job.get("categories") or {}).get("commitment") or "",
            "workplace": job.get("workplaceType") or "",
            "description": " ".join(parts),
        })
    return jobs, None


def fetch_ashby(company):
    url = f"https://api.ashbyhq.com/posting-api/job-board/{company['token']}"
    data, error = get_json(url)
    if error:
        return None, error

    jobs = []
    for job in data.get("jobs", []):
        if job.get("isListed") is False:
            continue

        location = job.get("location") or ""
        if job.get("isRemote") and "remote" not in location.lower():
            location = location + " (Remote)"

        jobs.append({
            "company": company["name"],
            "title": job.get("title", ""),
            "location": location,
            "url": job.get("jobUrl") or job.get("applyUrl", ""),
            "updated": job.get("publishedAt", ""),
            "posted": job.get("publishedAt", ""),
            "kind": job.get("employmentType") or "",
            "workplace": job.get("workplaceType") or "",
            "description": job.get("descriptionPlain") or clean_html(job.get("descriptionHtml", "")),
        })
    return jobs, None


# ---------- The remote control: board name -> reader ----------
FETCHERS = {"greenhouse": fetch_greenhouse, "lever": fetch_lever, "ashby": fetch_ashby}


def fetch_company_jobs(company):
    fetcher = FETCHERS.get(company["board"])
    if fetcher is None:
        return company, None, f"{company['name']}: unknown board type '{company['board']}'"

    jobs, error = fetcher(company)
    if error:
        return company, None, f"{company['name']}: {error}"
    return company, jobs, None


# ---------- Location check ----------
US_STATES = dict(zip(
    ("Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|"
     "Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|"
     "Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|"
     "New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|"
     "Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|"
     "Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming|District of Columbia").split("|"),
    "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split(),
))


def location_matches(job_location, place):
    job_small = job_location.lower()
    place_small = place.lower()

    # "Remote" means: remote AND not in another country
    if place_small == "remote":
        if "remote" not in job_small:
            return False
        for foreign in NON_US_PLACES:
            pattern = r"(?<![a-z])" + re.escape(foreign) + r"(?![a-z])"
            if re.search(pattern, job_small):
                return False
        return True

    state = next((name for name, code in US_STATES.items() if name.casefold() == place_small or code == place), None)
    if state:
        if state == "Virginia" and not re.search(r"(?<!west )\bvirginia\b", job_small):
            named = False
        else:
            named = bool(re.search(r"\b" + re.escape(state.lower()) + r"\b", job_small))
        return named or bool(re.search(r"(?:^|[,;(/–-]\s*)" + US_STATES[state] + r"(?=$|[\s,;)/–-])", job_location))
    return bool(re.search(r"\b" + re.escape(place_small) + r"\b", job_small))


# ---------- Search all companies at once ----------
def ask_every_company(companies=COMPANIES):
    # 24 helpers ask the job boards at the same time
    with ThreadPoolExecutor(max_workers=24) as pool:
        return list(pool.map(fetch_company_jobs, companies))


def add_description(job):
    # Greenhouse jobs arrive without their description, so get it now. Others already have one
    if not job["description"] and job.get("details_url"):
        data, error = get_json(job["details_url"])
        if not error:
            return {**job, "description": clean_html(data.get("content", "")), "posted": job.get("posted") or data.get("first_published") or ""}
    return job


def search_jobs(title_words, locations=(), companies=COMPANIES, max_per_company=3, max_results=10, answers=None, max_age=None, job_filter=None):
    # "answers" = what the companies already told us. Without it, we ask them all again
    if answers is None:
        answers = ask_every_company(companies)

    results = []
    problems = []

    for company, jobs, error in answers:
        if error:
            problems.append(error)
            continue

        count = 0
        for job in jobs:
            if count >= max_per_company:
                break

            if job_filter and not job_filter(job):
                continue
            if max_age is not None:
                raw = job.get("posted")
                try:
                    posted = (datetime.fromtimestamp(int(raw) / 1000, timezone.utc)
                              if str(raw).isdigit() else datetime.fromisoformat(str(raw).replace("Z", "+00:00")))
                except (ValueError, OverflowError, OSError):
                    continue
                if not timedelta(0) <= datetime.now(timezone.utc) - posted.replace(tzinfo=posted.tzinfo or timezone.utc) < timedelta(days=max_age):
                    continue

            # Does the title match any of my words?
            title_small = job["title"].lower()
            title_ok = False
            for word in title_words:
                if word.lower() in title_small:
                    title_ok = True

            # Is it in one of my locations? (no locations = anywhere)
            if len(locations) == 0:
                location_ok = True
            else:
                location_ok = False
                for place in locations:
                    if location_matches(job["location"], place):
                        location_ok = True

            if title_ok and location_ok:
                results.append((count, job))
                count = count + 1

    # Be fair: the first job of every company, then the second job of every company, and so on
    results.sort(key=lambda pair: pair[0])
    chosen = [job for _, job in results[:max_results]]

    with ThreadPoolExecutor(max_workers=16) as pool:
        return list(pool.map(add_description, chosen)), problems
