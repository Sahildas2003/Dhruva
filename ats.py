"""Dhruva's ATS check: 19 checks, 100 points, plain code. The same resume always gets the same score."""
import re
from resume_parts import DATE_RANGE, ONE_DATE, join_resume
from skills import find_skills
from tailor import BUZZWORDS

GOAL = 85
GROUPS = ["Easy to read by software", "Strong bullet points", "Skills and links", "Clear and short"]
WEAK_STARTS = ("responsible", "worked", "helped", "assisted", "participated", "involved", "tasked", "handled", "duties", "did", "doing", "working", "helping", "was", "were", "been")
IRREGULAR = {"built", "led", "wrote", "ran", "cut", "grew", "won", "taught", "made", "set", "drove", "began", "took", "brought", "sold", "spoke", "gave", "found", "held", "kept", "met", "oversaw", "rebuilt", "rewrote", "sped", "fine-tuned", "put"}


def points_of(text):
    return [line[2:].strip() for line in text.split("\n") if line.startswith("• ")]


def first_word(line):
    found = re.match(r"[A-Za-z-]+", line)
    return found[0].lower() if found else ""


def share(good, everything):
    return len(good) / len(everything) if everything else 0


def check_resume(profile, facts=None):
    # Returns (score, checks). Each check: group, title, got, most, how to fix it, lines to look at, and which part to open
    facts = facts or {}
    parts = profile["parts"]
    text = join_resume(profile)
    bullets = [b for key in ("experience", "projects", "leadership") for b in points_of(parts.get(key, ""))]
    where = "experience" if parts.get("experience") else "projects"
    checks = []

    def add(group, title, most, part_done, fix, lines=(), go=where):
        checks.append({"group": GROUPS[group], "title": title, "most": most, "got": round(most * max(0, min(1, part_done)), 1), "fix": fix, "lines": list(lines)[:3], "go": go})

    # ---------- 1. Easy to read by software (40) ----------
    add(0, "Email address", 5, bool(profile.get("email")), "Add your email at the top of the page, in normal text.", go="contact")
    add(0, "Phone number", 4, bool(profile.get("phone")), "Add your phone number at the top, in normal text.", go="contact")
    add(0, "Name at the top", 3, bool(profile.get("name")), "Put your full name on the very first line.", go="contact")
    work = 1 if parts.get("experience") else 0.6 if parts.get("projects") else 0
    add(0, "Experience section", 6, work, "Add a heading that says exactly Experience. Internships and part-time jobs count." if work < 1 else "", go="experience")
    add(0, "Education section", 5, bool(parts.get("education")), "Add a heading that says exactly Education, with your degree, school and dates.", go="education")
    add(0, "Skills section", 6, bool(parts.get("skills")), "Add a heading that says exactly Skills, and list your skills with commas between them.", go="skills")
    dated = len(DATE_RANGE.findall(parts.get("experience", "") + "\n" + parts.get("education", ""))) + 0.5 * bool(re.search(ONE_DATE, parts.get("education", ""), re.I))
    add(0, "Clear dates", 5, dated / 2, "Give every job and degree a start and an end, like Jun 2024 - Nov 2024.")
    layout = 1
    if facts.get("tables") or facts.get("columns"):
        layout = 0.2
    elif facts.get("pictures"):
        layout = 0.6
    add(0, "Simple one-column layout", 4, layout, "Tables, side-by-side columns and pictures can mix up your words. Use one column. The Word file you can download here already does.", go="download")
    odd = facts.get("odd_bullets")
    add(0, "Normal bullet symbols", 2, 0 if odd else 1, f"Your file's bullet dots turn into \"{odd}\" when software reads them. Use a plain round dot. The Word file you can download here already does.", go="download")

    # ---------- 2. Strong bullet points (35) ----------
    add(1, "Enough bullet points", 5, len(bullets) / 6, "Write at least 6 bullet points about what you did in jobs and projects.")
    numbered = [b for b in bullets if re.search(r"\d", re.sub(r"\b(19|20)\d{2}\b", "", b))]
    plain = [b for b in bullets if b not in numbered]
    add(1, "Results with numbers", 12, share(numbered, bullets) / 0.5, "At least half of your bullets should have a real number: how many, how much, how fast. Only use numbers that are true.", plain)
    strong = [b for b in bullets if (first_word(b).endswith("ed") or first_word(b) in IRREGULAR) and first_word(b) not in WEAK_STARTS]
    add(1, "Starts with an action word", 9, share(strong, bullets) / 0.8, "Start each bullet with what you did, like Built, Led, Cut or Trained.", [b for b in bullets if b not in strong])
    weak = [b for b in bullets if first_word(b) in WEAK_STARTS or re.search(r"responsible for|duties included|in charge of", b, re.I)]
    add(1, "No weak openings", 5, 1 - share(weak, bullets) * 2.5 if bullets else 0, "Swap openings like \"Worked on\" or \"Responsible for\" for what you really did.", weak)
    first_person = [b for b in bullets if re.search(r"\b(I|my|me|we|our)\b", b)]
    add(1, "No I, my or we", 4, 1 - share(first_person, bullets) * 3 if bullets else 0, "Leave out I, my and we. Write \"Built a tool\", not \"I built a tool\".", first_person)

    # ---------- 3. Skills and links (10) ----------
    known = find_skills(text)
    add(2, "Skills that software knows", 6, len(known) / 10, "List at least 10 real tools or skills by their common names, like Python, SQL or Excel.", go="skills")
    add(2, "LinkedIn or GitHub link", 4, bool(profile.get("linkedin") or profile.get("github") or profile.get("website")), "Add your LinkedIn or GitHub address at the top.", go="contact")

    # ---------- 4. Clear and short (15) ----------
    count = len(text.split())
    add(3, "Good length", 5, 1 if 250 <= count <= 900 else count / 250 if count < 250 else 900 / count, f"Your resume has {count} words. Between 250 and 900 is easiest to read, which is one or two pages.", go="summary")
    long_ones = [b for b in bullets if len(b.split()) > 32]
    add(3, "Short bullet points", 4, 1 - share(long_ones, bullets) * 2 if bullets else 0, "Keep each bullet under about 30 words. Cut a long one into two.", long_ones)
    used = [word for word in BUZZWORDS if re.search(rf"\b{re.escape(word)}\b", text, re.I)]
    add(3, "No empty buzzwords", 3, 1 - len(used) / 3, "Take out words that say nothing: " + ", ".join(used) + ".", go="summary")
    starts = [first_word(b) for b in bullets]
    repeated = sorted({w for w in starts if w and starts.count(w) > 3})
    add(3, "Different action words", 3, 1 - len(repeated) / 2, "You start many bullets with the same word: " + ", ".join(repeated) + ". Mix them up.")

    return round(sum(c["got"] for c in checks) + 1e-9), checks


def fixes_for(checks):
    # What still costs points, biggest gain first
    left = [{**c, "gain": round(c["most"] - c["got"], 1)} for c in checks if c["most"] - c["got"] >= 0.3]
    return sorted(left, key=lambda c: -c["gain"])


def group_scores(checks):
    return [(g, sum(c["got"] for c in checks if c["group"] == g), sum(c["most"] for c in checks if c["group"] == g)) for g in GROUPS]
