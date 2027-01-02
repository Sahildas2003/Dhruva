"""Decides what to write in a company's form. Only facts the person gave us. Anything else returns None, and we ask them."""
import re
from datetime import date
from urllib.parse import parse_qsl, urlsplit
from question_list import SKIP

US_WORDS = r"\b(?:united states|u\.?s\.?a?\.?|america)\b"
DECLINE = r"decline|prefer not|not to (?:say|answer|disclose|identify)|don.?t wish|do not wish|do not want|don.?t want"
# Promises and permissions: a person has to say yes to these, never a program
PROMISES = r"\bi (?:agree|consent|certify|acknowledge|confirm|understand|accept|have read)|privacy (?:policy|notice|statement)|\bcertif|acknowledg|consent|terms (?:of|and)|signature|ai policy|arbitration"


AI_RULE = r"\b(?:ai|a\.i\.|artificial intelligence|generative|chatgpt|llms?)\b"
AFFIRM = r"^(?:yes\b|i (?:agree|acknowledge|accept|consent|confirm|understand|certify|have read)|agree|acknowledge|accept|confirm)"


def no_ai_rule(field):
    # A prohibition is different from a question asking whether AI was used.
    words = f"{field['label']} {field.get('help', '')}".lower()
    if field.get("kind") == "long" or not re.search(AI_RULE, words):
        return False
    if re.search(r"note ?takers?|transcri", words):
        return False
    return bool(re.search(r"not (?:allowed|permitted|authorized)\s+to use|must not use|do not use|shall not use|prohibit(?:ed|s|ion)?|without (?:any )?(?:the use of )?(?:ai|artificial intelligence)|(?:have not|will not|did not)\s*[,;:]?\s*(?:use|used)|no (?:use of )?ai|ai.{0,60}(?:not allowed|not permitted|prohibited|must not be used)", words))


def only_me(field):
    # "I personally completed this application", or a legal contract like arbitration. A program must never say yes to these
    words = " ".join([field["label"], field.get("help", ""), *field["options"][:3]]).lower()
    return field["kind"] != "long" and bool(re.search(r"personally (?:completed|filled|prepared|wrote)|my own work|without (?:any |the )?(?:help|assistance)|arbitrat|class action|waive", words))


def is_promise(field):
    only = field["options"][0] if len(field["options"]) == 1 else ""
    return only_me(field) or bool(re.search(PROMISES, f"{field['label']} {only}".lower()))


def agree_with(field, facts):
    # The answer that means "I agree". It is written in the form, and sent only after the person has read it and pressed Send
    if re.search(r"note ?takers?|transcri|\brecord(?:ed|ing)\b|share my (?:resume|contact|information)|\bsms\b|text messages", field["label"].lower()):
        return None        # a free choice, not a rule: the person chooses
    if field["kind"] == "tick":
        return "Yes"
    if field["options"]:
        hits = [option for option in field["options"] if re.search(AFFIRM, option.lower())]
        return hits[0] if len(hits) == 1 else field["options"][0] if len(field["options"]) == 1 else None
    if field["kind"] == "text" and re.search(r"certify|signature|sign", f"{field['label']} {field.get('help', '')}".lower()):
        return f"{facts.get('name', '')}, {date.today():%m/%d/%Y}" if re.search(r"date", field.get("help", "").lower()) else facts.get("name")
    return None


def ordinary(line):
    """A plain "I read the privacy notice" or "my information is true" box.
    Only these may be ticked without showing them, and only if the person switched that on. Everything else is shown first."""
    words = f"{line['label']} {line.get('help') or ''} {line['value']}".lower()
    if re.search(AI_RULE, words) or re.search(r"arbitrat|waive|class action|background|consumer report|credit|drug|\bsms\b|text messages|whatsapp|marketing|at.will|terms (?:of|and)|disclos|compete|record|transcri|note ?taker|talent (?:community|pool|network)|future (?:job|role|opening|opportunit)|share|sell|third part|retain|biometric|personally|my own work|assistance|signature|sign here", words):
        return False
    return bool(re.search(r"privacy (?:policy|notice|statement)|\b(?:true|accurate|correct)\b", words))


# The same question in many words. An answer to one of them counts for all of them
SAME = {
    "able": r"essential (?:job )?functions",
    "adult": r"\b18\+? ?(?:years|or older)|at least 18|over 18|legal working age",
    "start_sponsor": r"sponsor.*to (?:begin|start|commence)",
    "sanctions": r"sanction|export control",
    "sms": r"\bsms\b|text messages|whatsapp",
    "notes": r"note ?taker|transcri|be recorded",
    "partners": r"share my (?:resume|contact|information)",
}


def same_as(label):
    return next((key for key, words in SAME.items() if re.search(words, label.lower())), None)


def remembered(label, own):
    # The person's own earlier answer to this question, or to the same question in other words
    if simple(label) in own:
        return own[simple(label)]
    key = same_as(label)
    return next((value for old, value in own.items() if key and same_as(old) == key), None)


def about_you(field):
    # Voluntary questions about the person: race, gender, veteran and so on
    return bool(re.search(r"\brace\b|racial|ethnic|\bgender\b|pronoun|veteran|disabilit|orientation|transgender|lgbt", field["label"].lower()))


def personally(field):
    # "I personally completed this application": with Dhruva that isn't true, so Dhruva never says it
    words = f"{field['label']} {field.get('help', '')}".lower()
    return field["kind"] != "long" and bool(re.search(r"personally (?:completed|filled|prepared|wrote)|my own work|without (?:any |the )?(?:help|assistance)", words))


def propose(field, facts):
    """An answer from what the person told us earlier. Returns (answer or None, sure).
    sure = write it at once. Not sure = the person confirms it with one tap."""
    label, options = field["label"].lower(), field["options"]
    key = same_as(label)
    option = lambda words: next((one for one in options if re.search(words, one.lower())), None)
    if about_you(field):
        # A finer answer from an earlier form ("Asian: South Asian"), otherwise "I'd rather not say". These questions are voluntary
        if re.search(r"\brace\b|racial|ethnic", label):
            for old, value in facts["own"].items():
                if re.search(r"\brace\b|racial|ethnic", old) and isinstance(value, str):
                    hit = best_option(options, value.split(":")[-1])
                    if hit:
                        return hit, True
        return option(DECLINE), True
    if re.search(r"how did you (?:\w+ )?(?:hear|find|learn)|where did you (?:\w+ )?(?:hear|find|see)|hear(?:d)? about", label):
        # True for every job here: Dhruva found it on the company's own job board
        if options:
            return option(r"job board|job site") or option(r"career|company (?:web)?site|our website") or option(r"^other|internet|online|web"), True
        return "Company job board", True
    if key == "adult":
        return option(r"^yes") or "Yes", bool(re.search(r"bachelor|master", (facts.get("resume_text") or "").lower()))
    if key == "able":
        return option(r"^yes") or "Yes", False
    if key in ("sms", "notes", "partners"):
        return option(r"^no\b"), True        # a free choice: the private answer, unless the person chose another one before
    if key == "sanctions":
        return option(r"none of|^no\b|not applicable"), False
    if key == "start_sponsor" and facts.get("us_authorized") == "Yes":
        return option(r"^no\b") or "No", False
    if "citizen" in label or "immigration status" in label:
        if facts.get("sponsorship") != "Yes":
            return None, False
        return option(r"^\W*(?:\w\W+)?other|non.?citizen|not a u\.?s|^no\b"), False
    if "clearance" in label and facts.get("clearance") == "No":
        return option(r"never|^none|^no\b|not applicable"), True
    if only_me(field) and not personally(field):
        return agree_with({**field, "help": ""}, facts), False        # a legal contract: the person reads it and confirms
    return None, False


def web(link):
    return link if not link or link.startswith("http") else f"https://{link}"


def worked_there(company, resume):
    return bool(company) and bool(re.search(rf"\b{re.escape(simple(company))}\b", simple(resume)))


def simple(label):
    # "First Name*" and "first name" are the same question
    return " ".join(re.sub(r"[^a-z0-9+#$ ]+", " ", label.lower()).split())


OTHER_WORDS = {"man": "male", "woman": "female"}


def best_option(options, wanted):
    # Picks the option that means the same as our answer, only when exactly one does
    if wanted is None:
        return None
    want = simple(str(wanted))
    clean = [(simple(option), option) for option in options]
    for test in (lambda o: o == want, lambda o: re.match(rf"{re.escape(want)}\b", o), lambda o: want not in ("yes", "no") and len(want) > 2 and re.search(rf"\b{re.escape(want)}\b", o)):
        hits = [option for o, option in clean if test(o)]
        if len(hits) == 1:
            return hits[0]
    return None


def in_us(place):
    return bool(re.search(US_WORDS + r"|\b(?:AL|AK|AZ|AR|CA|CO|CT|DC|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY)\b", place)
                or re.search(US_WORDS + r"|new york|san francisco|seattle|boston|austin|chicago", place.lower()))


def answer_for(label, facts, place=""):
    """facts = everything the person saved: profile, answers, and their own answers to company questions."""
    q = simple(label)
    a = facts.get
    old = remembered(label, {simple(key): value for key, value in facts["own"].items()})
    if old is not None:
        return old
    if re.search(PROMISES, label.lower()):
        return None
    name = a("name", "").split()
    us_job = bool(re.search(US_WORDS, label.lower())) or in_us(place)

    # Who you are
    if re.fullmatch(r"(?:legal |given )?first name(?: legal)?", q): return name[0] if name else None
    if re.fullmatch(r"(?:legal )?(?:last name|surname|family name)", q): return name[-1] if len(name) > 1 else None
    if re.fullmatch(r"(?:your |legal |full |full legal |candidate )*name", q): return " ".join(name) or None
    if re.match(r"preferred (?:first )?name", q): return (" ".join(name) if "last" in q or "full" in q else name[0]) if name else None
    if re.fullmatch(r"(?:your )?e ?mail(?: address)?", q): return a("email")
    if re.fullmatch(r"(?:your |mobile |cell )*(?:phone|telephone)(?: number)?", q): return a("phone")
    if "linkedin" in q and not re.search(r"hear|find", q): return web(a("linkedin"))
    if "github" in q: return web(a("github"))
    if re.fullmatch(r"(?:personal )?(?:website|portfolio)(?: url| link| or portfolio)*", q): return web(a("website") or a("github"))

    # Where you live
    lives_in_us = a("home_state") not in (None, "", "Outside the US")
    if lives_in_us and re.fullmatch(r"(?:north america|remote|anywhere|worldwide|global)?(?: remote)?", simple(place)):
        us_job = True        # a remote job, and the person lives in the US
    if q in ("country", "country of residence", "current country"): return "United States" if lives_in_us else None
    if q in ("state", "state of residence", "current state"): return a("home_state") if lives_in_us else None
    if re.search(r"\bstate\b", q) and re.search(r"resid|live|located|home", q) and not re.search(r"united states|relocat", q): return a("home_state") if lives_in_us else None
    if q in ("city", "current city"): return a("city")
    if q in ("location", "location city", "current location", "where are you located", "where are you currently located"):
        return ", ".join(x for x in (a("city"), a("home_state")) if x) if a("city") else a("location")
    if re.fullmatch(r"(?:zip|postal|zip postal)(?: code)?", q): return a("zip")
    if re.fullmatch(r"(?:street )?address(?: line 1)?", q): return a("street")

    # Right to work. Dhruva only knows the answer for the United States
    if "sponsor" in q or "visa" in q:
        if not us_job or a("sponsorship") is None: return None
        if re.search(r"without (?:\w+ )*sponsor|without (?:\w+ )*visa", q):
            return "Yes" if a("us_authorized") == "Yes" and a("sponsorship") == "No" else "No"
        if re.search(r"to (?:begin|start|commence)", q) and "future" not in q:
            return a("sponsor_now") if a("sponsorship") == "Yes" else a("sponsorship")
        return a("sponsorship") if re.search(r"require|need", q) else None
    if re.search(r"(?:authori[sz]ed|eligible|right|permitted) to work|work authori[sz]ation", q):
        return a("us_authorized") if us_job else None
    if "clearance" in q and re.search(r"(?:have|hold|possess)", q) and not re.search(r"obtain|eligib|able|willing", q): return a("clearance")

    # The job itself
    if re.search(r"\brelocat", q): return a("relocate") if re.search(r"willing|open|able|would you", q) else None
    if re.search(r"(?:salary|compensation|pay)", q) and re.search(r"expect|desired|requirement|target", q):
        return f"${a('pay_min'):,} to ${a('pay_max'):,} a year" if a("pay_min") and a("pay_max") else None
    if "notice period" in q: return f"{a('notice_days')} days" if a("notice_days") is not None else None
    if re.search(r"(?:when|earliest|soonest).*(?:start|begin|available)|available start date|^start date$", q): return a("start_when")
    if re.fullmatch(r"(?:how many )?(?:total )?years of (?:total )?(?:professional |work |full time )*(?:work )?experience(?: do you have)?", q): return f"{a('years'):g}" if a("years") is not None else None
    if re.search(r"non ?compete", q): return a("non_compete")
    if re.search(r"willing to travel|would you travel|able to travel", q) and not re.search(r"\d", q): return a("travel")
    if re.search(r"how did you (?:hear|find)|where did you (?:hear|find)|heard about", q): return a("heard_from")

    # School
    if re.fullmatch(r"(?:highest )?(?:degree|level of education|education level)(?: obtained| completed)?|highest level of education(?: completed| obtained)?", q): return a("degree")
    if re.fullmatch(r"(?:school|university|college)(?: name| university)?", q) or re.search(r"which (?:university|school|college)", q): return a("school")
    if re.fullmatch(r"(?:discipline|major|field of study|area of study)", q): return a("field")
    if re.fullmatch(r"(?:expected )?graduation year|year of graduation", q): return str(a("grad_year")) if a("grad_year") else None
    if q in ("gpa", "cumulative gpa", "overall gpa"): return a("gpa")

    # Optional questions about you. No answer saved means "I'd rather not say"
    for key, words in (("gender", r"\bgender\b"), ("ethnicity", r"\brace\b|ethnicity"), ("veteran", r"veteran"), ("disability", r"disabilit")):
        if re.search(words, q):
            return a(key) or SKIP
    if "hispanic" in q:
        group = a("ethnicity")
        return SKIP if group in (None, "", SKIP, "Two or more") else "Yes" if group == "Hispanic or Latino" else "No"

    # You and this company
    company, resume = a("company") or "", a("resume_text") or ""
    if company and re.search(r"(?:employed|worked|employee|work(?:ing)?) (?:by|for|at|with|of)\b", q) and re.search(r"previous|past|ever|former|have you|currently", q) and simple(company).split()[0] in q:
        return None if worked_there(company, resume) else "No"
    if re.search(r"\b(?:relative|family member)s?\b", q) and re.search(r"work|employ", q): return a("relatives")
    if re.search(r"(?:employed|worked|work) (?:by|for|at).*\bgovernment\b|government (?:employee|official)", q): return a("worked_gov")
    if re.search(r"interviewed|applied", q) and re.search(r"last (?:6|six|12|twelve) months|recent", q): return a("interviewed")
    if re.search(r"contact your (?:current|present) employer", q): return "No" if a("has_job") == "No" else None
    if re.search(r"end date year|graduation year", q) and "school" in q: return str(a("grad_year")) if a("grad_year") else None
    return None


def pick_answer(label, options, facts, place=""):
    # For questions with ready-made answers
    wanted = answer_for(label, facts, place)
    if wanted == SKIP:
        hits = [option for option in options if re.search(DECLINE, option.lower())]
        return hits[0] if hits else None
    if isinstance(wanted, list):
        found = [best_option(options, one) for one in wanted]
        return found if all(found) else None
    q = simple(label)
    if re.search(r"work authori[sz]ation|authori[sz]ed to work|work status", q) and len(options) > 2:
        # Whole sentences: "I am authorized..." or "I will require sponsorship..."
        needs = [option for option in options if re.search(r"require|need", option.lower()) and "sponsor" in option.lower() and not re.search(r"\b(?:not|without)\b", option.lower())]
        if facts.get("sponsorship") == "Yes":
            return needs[0] if len(needs) == 1 else None
        free = [option for option in options if re.search(r"\bauthorized\b", option.lower()) and not re.search(r"sponsor|unknown|\bnot\b", option.lower())]
        if facts.get("sponsorship") == "No" and facts.get("us_authorized") == "Yes" and len(free) == 1:
            return free[0]
    if wanted in ("Yes", "No") and ("veteran" in q or "disabilit" in q):
        # These come as whole sentences: "I am not a protected veteran", "No, I do not have a disability"
        no = r"\bnot\b(?!.*(?:wish|want|answer))|^no\b"
        hits = [option for option in options if not re.search(DECLINE, option.lower()) and bool(re.search(no, option.lower())) == (wanted == "No")]
        return hits[0] if len(hits) == 1 else None
    if isinstance(wanted, str) and not best_option(options, wanted):
        # "Yes, I consent" also fits "Yes"
        first = re.match(r"(yes|no)\b", wanted.lower())
        hits = [option for option in options if first and re.match(rf"{first[1]}\b", option.lower())]
        if len(hits) == 1:
            return hits[0]
    return best_option(options, wanted) or best_option(options, OTHER_WORDS.get(str(wanted).lower()))


def form_link(job):
    # The page with the form itself, or None when it's a job system Dhruva doesn't know
    url = job["url"].split("#")[0]
    details = re.search(r"/boards/([\w-]+)/jobs/(\d+)", job.get("details_url") or "")
    direct = re.search(r"greenhouse\.io/([\w-]+)/jobs/(\d+)", url)
    found = details or direct
    if found:
        return f"https://job-boards.greenhouse.io/embed/job_app?for={found[1]}&token={found[2]}"
    base = url.split("?")[0].rstrip("/")
    if re.match(r"https://jobs(?:\.eu)?\.lever\.co/[\w-]+/[\w-]{36}", base):
        return base.removesuffix("/apply") + "/apply"
    if re.match(r"https://jobs\.ashbyhq\.com/[^/]+/[\w-]{36}", base):
        return base.removesuffix("/application") + "/application"
    return None


def posting_key(job):
    """Identify one employer posting across job links and application links."""
    url = urlsplit(job["url"])
    form = urlsplit(job.get("form") or form_link(job) or "")
    for link in (form, url):
        host = (link.hostname or "").lower()
        params = dict(parse_qsl(link.query))
        path = link.path.rstrip("/")
        if host == "greenhouse.io" or host.endswith(".greenhouse.io"):
            match = re.search(r"/jobs/(\d+)$", path)
            token = match[1] if match else params.get("token", "")
            if token.isdigit():
                return ("greenhouse", token)
        if params.get("gh_jid", "").isdigit():
            return ("greenhouse", params["gh_jid"])
        if host in {"jobs.lever.co", "jobs.eu.lever.co", "jobs.ashbyhq.com"}:
            match = re.fullmatch(r"/[^/]+/([\da-fA-F-]{36})(?:/apply|/application)?", path)
            if match:
                return ("ashby" if host == "jobs.ashbyhq.com" else "lever", match[1].lower())
    query = tuple(sorted((key, value) for key, value in parse_qsl(url.query)
                         if not key.lower().startswith("utm_") and key.lower() not in {"gh_src", "ref", "source"}))
    return ("url", url.netloc.lower(), url.path.rstrip("/"), query)


def text_limits(field):
    """Read maximum characters/words from the field attributes and its instructions."""
    if field.get("kind") not in ("text", "long"):
        return None, None
    chars = field.get("maxLength") or field.get("max_chars")
    words = field.get("max_words")
    limits = {"character": [chars] if isinstance(chars, int) and chars > 0 else [],
              "word": [words] if isinstance(words, int) and words > 0 else []}
    text = " ".join(str(field.get(key) or "") for key in ("label", "help", "error", "validation"))
    patterns = (
        r"(?:max(?:imum)?(?: length)?(?: of)?|up to|no more than|at most|limit(?:ed)?(?: (?:your |the )?(?:answer|response))?(?: to)?|within)\s*[:(]?\s*([\d,]+)\s*(characters?|chars?|words?)",
        r"([\d,]+)\s*(characters?|chars?|words?)\s*(?:max(?:imum)?|limit|or (?:fewer|less)|or fewer characters)",
        r"\b([\d,]+)\s*(characters?|chars?|words?)\s*[-–]\s*limit",
        r"\(\s*([\d,]+)\s*(characters?|chars?|words?)\s*\)",
    )
    for pattern in patterns:
        for raw, unit in re.findall(pattern, text, re.I):
            try:
                n = int(raw.replace(",", ""))
            except ValueError:
                continue
            if n > 0:
                limits["word" if unit.lower().startswith("word") else "character"].append(n)
    for unit, raw in re.findall(r"(character|char|word)\s+limit\s*(?:is|:)?\s*([\d,]+)", text, re.I):
        n = int(raw.replace(",", ""))
        if n > 0:
            limits["word" if unit.lower() == "word" else "character"].append(n)
    return tuple(min(values) if values else None for values in limits.values())


def text_size(answer):
    # HTML maxlength uses UTF-16 code units, including spaces and emoji.
    return len(answer.encode("utf-16-le")) // 2, len(answer.split())


def length_problem(answer, max_chars=None, max_words=None):
    if not isinstance(answer, str):
        return None
    chars, words = text_size(answer)
    issues = []
    if max_chars and chars > max_chars:
        issues.append(f"{chars} characters; maximum {max_chars}")
    if max_words and words > max_words:
        issues.append(f"{words} words; maximum {max_words}")
    return "; ".join(issues) or None
