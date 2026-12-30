import re

USER_LEVELS = {
    "student": 0,
    "new_grad": 0,
    "junior": 2,
    "mid": 4,
    "senior": 6,
}

LEVEL_WORDS = [
    ("Internship", ["intern", "internship", "co-op"]),
    ("Staff+", ["staff", "principal", "distinguished", "director", "head of"]),
    ("Senior", ["senior", "sr", "lead"]),
    ("Junior", ["junior", "jr", "new grad", "graduate", "entry level", "entry-level", "associate"]),
]

LEVEL_YEARS = {"Internship": 0, "Junior": 0, "Mid": 3, "Senior": 5, "Staff+": 8}


def has_word(text, word):
    pattern = r"(?<![a-z0-9])" + re.escape(word) + r"(?![a-z0-9])"
    return re.search(pattern, text.lower()) is not None


def detect_job_level(title):
    for level, words in LEVEL_WORDS:
        for word in words:
            if has_word(title, word):
                return level
    return "Mid"


def find_years_required(description):
    numbers = re.findall(r"(\d{1,2})\s*(?:\+|-\s*\d{1,2})?\s*(?:years|yrs)", description.lower())

    years = []
    for n in numbers:
        value = int(n)
        if 0 < value <= 15:
            years.append(value)

    if len(years) == 0:
        return None
    return min(years)


def check_level_fit(job, user_level):
    level = detect_job_level(job["title"])
    years_needed = find_years_required(job["description"])
    full_text = job["title"] + " " + job["description"]
    needs_phd = has_word(full_text, "phd") or has_word(full_text, "ph.d")
    user_years = USER_LEVELS[user_level]

    # Internships are special: you must be a student
    if level == "Internship":
        if user_level == "student":
            return level, "good", "Internship, and you're a student."
        return level, "not a fit", "Internships usually need you to be a student during the internship."

    # Collect honest facts, each saying where it comes from
    reasons = []
    required = LEVEL_YEARS[level]

    if level in ("Senior", "Staff+"):
        reasons.append(f"'{level}' roles usually need about {required}+ years.")

    if years_needed is not None:
        reasons.append(f"The description mentions {years_needed}+ years.")
        if years_needed > required:
            required = years_needed
    else:
        reasons.append("No years are listed in the description.")
        if level == "Mid":
            reasons.append("The title has no Senior/Staff word, so it may be open to strong new grads.")

    reasons.append(f"You have about {user_years} years.")

    # Decide
    gap = required - user_years
    if gap <= 0:
        fit = "good"
    elif gap <= 3:
        fit = "stretch"
    else:
        fit = "not a fit"

    if needs_phd:
        reasons.append("It mentions a PhD (check whether it's required or only preferred).")
        if fit == "good":
            fit = "stretch"

    return level, fit, " ".join(reasons)