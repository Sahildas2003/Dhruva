"""Turns resume text into parts (name, email, experience...) with plain code. No AI."""
import re
from datetime import date

# The names people give to each part of a resume
HEADINGS = {
    "summary": ["summary", "professional summary", "career summary", "profile", "professional profile", "about", "about me", "objective", "career objective"],
    "experience": ["experience", "work experience", "professional experience", "relevant experience", "employment", "employment history", "work history", "internship", "internships", "internship experience"],
    "education": ["education", "academic background", "academics", "education background", "qualifications"],
    "skills": ["skills", "technical skills", "core skills", "key skills", "technologies", "tech stack", "tools", "core competencies", "skills summary"],
    "projects": ["projects", "academic projects", "personal projects", "selected projects", "key projects", "ml projects", "featured projects"],
    "certifications": ["certifications", "certification", "certificates", "licenses", "courses", "training", "coursework"],
    "awards": ["awards", "honors", "honours", "achievements", "accomplishments"],
    "languages": ["languages"],
    "leadership": ["leadership", "volunteering", "volunteer experience", "volunteer work", "activities", "extracurricular activities", "extracurriculars", "leadership experience"],
    "publications": ["publications", "research", "research experience", "papers"],
}
TITLES = {"summary": "Summary", "experience": "Experience", "education": "Education", "skills": "Skills", "projects": "Projects",
          "certifications": "Certifications", "awards": "Awards", "languages": "Languages", "leadership": "Leadership", "publications": "Publications"}
MONTHS = {name: number for number, name in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}
BULLETS = "•●▪▫◦‣⁃∙○■□►▸➢➤✓✔*·\uf0b7\uf0a7\uf0d8\uf076\u25aa\x7f\x95"
ONE_DATE = r"(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?,?\s*|(?:0?[1-9]|1[0-2])\s*/\s*)?(?:19|20)\d{2}"
MONTH_ONLY = r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"        # the "Jun" in "Jun–Nov 2024"
DATE_RANGE = re.compile(rf"({ONE_DATE}|{MONTH_ONLY})\s*(?:-|–|—|to|until)\s*({ONE_DATE}|present|current|now|ongoing)", re.I)


def heading_of(line):
    # "WORK EXPERIENCE:" -> "experience". Returns None when the line isn't a heading
    line = line.strip()
    if not line[:1].isupper() or line.endswith((".", ",", ";")):
        return None        # the end of a sentence, not a heading
    clean = re.sub(r"[^a-z&/, ]", "", line.lower()).strip()
    if not clean or len(clean.split()) > 5:
        return None
    pieces = [p.strip() for p in re.split(r"&|/|,|\band\b", clean) if p.strip()]
    found = []
    for piece in [clean] if any(clean in names for names in HEADINGS.values()) else pieces:
        match = next((key for key, names in HEADINGS.items() if piece in names), None)
        if match is None:
            return None
        found.append(match)
    return found[0] if found else None


def glue(first, second):
    # Joins two halves of one sentence. "dash-" + "boards" is one word, "real-" + "time" keeps its hyphen
    if re.search(r"[a-z]-$", first) and second[:1].islower():
        piece = first.split()[-1][:-1].lower()
        keep = "-" in piece or piece in ("real", "end", "non", "multi", "self", "high", "low", "cross", "data", "full", "long", "short", "well", "time", "large", "small", "open", "part", "co", "pre", "in", "on")
        return (first if keep else first[:-1]) + second
    return first + " " + second


def tidy_lines(lines):
    # PDFs cut long bullets into several lines. Join them again, and use one kind of bullet
    tidy = []
    for raw in lines:
        line = re.sub(r"\s+", " ", raw).strip()
        if not line:
            continue
        starts = line[0] in BULLETS or line.startswith("{ ") or re.match(r"^[-–]\s", line)
        if starts:
            line = "• " + line[1:].strip()
        elif tidy and tidy[-1].startswith("• ") and (line[0].islower() or line[0].isdigit() or not tidy[-1].endswith((".", ";", "!"))) and not DATE_RANGE.search(line):
            if line[0].islower() or line[0].isdigit() or line[0] in "(+&" or tidy[-1].endswith((",", "-", "and", "with", "the", "of", "to", "for", "a", "in")):
                tidy[-1] = glue(tidy[-1], line)
                continue
        elif tidy and (line[0].islower() or re.search(r"[a-z]-$|\b(?:and|with|the|of|to|for|in)$", tidy[-1])) and not tidy[-1].endswith(".") and not DATE_RANGE.search(line):
            tidy[-1] = glue(tidy[-1], line)        # a long line without a bullet
            continue
        if line != "•":
            tidy.append(line)
    return tidy


def split_resume(text):
    # Returns {"name", "title", "email", "phone", "location", "linkedin", "github", "website", "parts": {...}}
    top, parts, now = [], {}, None
    for line in text.replace("\xa0", " ").split("\n"):
        heading = heading_of(line)
        if heading:
            now = heading
            parts.setdefault(now, [])
        elif now is None:
            top.append(line.strip())
        else:
            parts[now].append(line)
    head = "\n".join(top)
    whole = head if "@" in head else text

    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.]*\w", whole)
    phone = next((p.strip() for p in re.findall(r"\+?\(?\d[\d\s().-]{8,}\d", whole) if 10 <= len(re.sub(r"\D", "", p)) <= 14), "")
    linkedin = re.search(r"(?:www\.)?linkedin\.com/in/[\w%-]+", text, re.I)
    github = re.search(r"(?:www\.)?github\.com/[\w-]+", text, re.I)
    website = next((w for w in re.findall(r"https?://[^\s|,;)]+", head) if "linkedin" not in w.lower() and "github" not in w.lower()), "")
    place = re.search(r"\b([A-Z][A-Za-z.]+(?: [A-Z][A-Za-z.]+){0,2}, (?:[A-Z]{2}\b|[A-Z][a-z]+(?: [A-Z][a-z]+)?))", head)

    words = [line for line in top if line and "@" not in line and not re.search(r"\d{3}|https?:|\.com", line)]
    name = words[0] if words and len(words[0].split()) <= 6 else ""
    title = next((re.split(r"\s*\|\s*", line)[0] for line in words[1:3] if line[:1].isupper() and not line.endswith(".") and not heading_of(line) and len(line.split()) <= 9 and not (place and place[1] in line)), "")
    return {
        "name": name.title() if name.isupper() else name, "title": title, "email": email[0] if email else "", "phone": phone,
        "location": place[1] if place else "", "linkedin": linkedin[0] if linkedin else "", "github": github[0] if github else "", "website": website,
        "parts": {key: "\n".join(tidy_lines(lines)) for key, lines in parts.items() if any(line.strip() for line in lines)},
    }


def join_resume(profile):
    # The opposite: builds one clean, one-column resume text from the parts
    contact = [profile.get(key, "") for key in ("location", "phone", "email", "linkedin", "github", "website")]
    text = [profile.get("name", ""), profile.get("title", ""), " | ".join(item for item in contact if item)]
    for key, title in TITLES.items():
        if profile["parts"].get(key):
            text += ["", title.upper(), profile["parts"][key]]
    return "\n".join(line for i, line in enumerate(text) if line or i > 2).strip()


def month_number(raw, last=False):
    raw = raw.lower().strip()
    if raw in ("present", "current", "now", "ongoing"):
        return date.today().year * 12 + date.today().month
    year = int(re.search(r"(?:19|20)\d{2}", raw)[0])
    month = next((n for name, n in MONTHS.items() if raw.startswith(name)), None)
    slash = re.match(r"(\d{1,2})\s*/", raw)
    if slash:
        month = int(slash[1])
    return year * 12 + (month or (12 if last else 1))


def years_worked(profile):
    # Counts the months in the Experience part. Two jobs at the same time are counted once
    months = set()
    for start, end in DATE_RANGE.findall(profile["parts"].get("experience", "")):
        if not re.search(r"\d{4}", start):        # "Jun–Nov 2024": both months are in the same year
            year = re.search(r"\d{4}", end)
            if not year:
                continue
            start += " " + year[0]
        first, last = month_number(start), month_number(end, last=True)
        if first <= last <= first + 600:
            months.update(range(first, last + 1))
    return round(len(months) / 12, 1)
