"""Fills in company job forms with Chrome on your own Mac, in the background, without opening a window.
It runs beside Dhruva as a small helper. It never tries to get past a robot check: it opens a window and lets the person do it.
Start it with: python form_filler.py   (Dhruva does this by itself)"""
import fcntl
import json
import os
from concurrent.futures import ThreadPoolExecutor
import re
import signal
import subprocess
import sys
import time
from pathlib import Path
from form_answers import AI_RULE, about_you, agree_with, answer_for, is_promise, no_ai_rule, only_me, ordinary, personally, pick_answer, propose, simple, length_problem, text_limits

HOME = Path(os.getenv("DHRUVA_APPLY", Path.home() / ".dhruva" / "apply"))
QUEUE, STATUS, ALIVE = HOME / "queue", HOME / "status", HOME / "alive"
VERSION = "18"            # raise this when the helper changes, so an old one still running is replaced
WAIT = 6000              # the longest wait for one click, so one odd box can't hold up the whole line
KEEP_OPEN = 45 * 60      # after this many quiet seconds the helper closes
SENT = r"thank(?:s| you) (?:so much )?for (?:applying|your application|submitting)|application (?:was |has been )?(?:successfully )?(?:submitted|received)|successfully submitted|received your application"

# Runs inside the page: finds every question, and gives each one a number so we can come back to it
LOOK = r"""() => {
  const clean = s => (s || '').replace(/[\u2731*]/g, ' ').replace(/\s+/g, ' ').trim();
  const shown = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const boxOf = e => e.closest('fieldset:not(.phone-input), .application-question, [class*="fieldEntry"], .file-upload, .select__container, .field-wrapper, .checkbox');
  const wordsOf = (e, box) => {
    const own = e.id && document.querySelector('label[for="' + CSS.escape(e.id) + '"]');
    const group = box && box.querySelector('.upload-label, .application-label, legend, label');
    const many = e.type === 'radio' || e.type === 'checkbox' || e.type === 'file' || !own;
    return clean((many && group ? group : own || group || {}).innerText || e.getAttribute('aria-label') || e.placeholder);
  };
  // The small text and the links of one question. Sometimes they stand just below its box
  const around = box => { const w = box && (box.closest('.field-wrapper') || box); if (!w) return []; const next = w.nextElementSibling; return next && !next.querySelector('input, textarea, select, button') && !next.matches('input, button, script') ? [w, next] : [w]; };
  const helpOf = (e, box) => { const parts = around(box); const described = (e.getAttribute('aria-describedby') || '').split(/\s+/).map(id => document.getElementById(id)).filter(Boolean); const d = (e.id && document.getElementById(e.id + '-description')) || (parts[0] && parts[0].querySelector('[id$="-description"], [class*="description" i]')) || parts[1]; return clean([...new Set([...described, d].filter(Boolean))].map(el => el.innerText).join(' ')).slice(0, 1500); };
  // Greenhouse has the same words for a job and for a school: "End date year". The name of the box says which one it is
  const place = (e, words) => /^(company-name|title|start-date|end-date|current-role)-/.test(e.id) ? 'Most recent job: ' + words : /^(start|end)-(year|month)--/.test(e.id) ? 'School: ' + words : words;
  const out = [], done = new Set();
  const add = (els, box, kind, label, options, required, value) => { // A box keeps its number for as long as the page lives, even when other boxes come and go
    const old = els[0].getAttribute('data-dhruva'); const id = old ? old.split('-')[0] : String(window.__dhruva = (window.__dhruva || 0) + 1); els.forEach((e, i) => e.setAttribute('data-dhruva', id + '-' + i)); out.push({ id, kind, label, options, required, value, maxLength: els[0].maxLength > 0 ? els[0].maxLength : null, error: clean([els[0].validationMessage, els[0].id && (document.getElementById(els[0].id + '-error') || {}).innerText, box && (box.querySelector('[role="alert"], [id$="-error"], [class*="error-message" i]') || {}).innerText].filter(Boolean).join(' ')), inputType: els[0].type || "", invalid: els.some(e => e.getAttribute('aria-invalid') === 'true' || (e.willValidate && !e.validity.valid)) || !!(box && box.querySelector('[aria-invalid=true]')), name: els[0].id || '', help: helpOf(els[0], box), links: around(box).flatMap(w => [...w.querySelectorAll('a[href^="http"]'), ...(w.matches('a[href^="http"]') ? [w] : [])]).map(a => a.href).slice(0, 3) }); };
  for (const e of document.querySelectorAll('input, textarea, select')) {
    if (['hidden', 'submit', 'button', 'search', 'password'].includes(e.type) || /captcha/i.test(e.name + e.id) || /requiredInput/.test(e.className) || done.has(e)) continue;
    const box = boxOf(e); if (e.type !== 'file' && !shown(e) && !['radio', 'checkbox'].includes(e.type)) continue;
    const label = place(e, wordsOf(e, box));
    const required = e.required || e.getAttribute('aria-required') === 'true' || !!(box && (box.getAttribute('aria-required') === 'true' || box.querySelector('.required, [class*="_required_"], .required-field') || /\*/.test((box.querySelector('label, legend') || {}).innerText || '')));
    if (e.type === 'radio' || e.type === 'checkbox') {
      const yesno = box && [...box.querySelectorAll('button')].filter(b => /^(yes|no)$/i.test(b.innerText.trim()));
      if (yesno && yesno.length === 2) { add(yesno, box, 'buttons', label, yesno.map(b => b.innerText.trim()), required, ''); box.querySelectorAll('input').forEach(x => done.add(x)); continue; }
      const all = box ? [...box.querySelectorAll('input[type=' + e.type + ']')] : [e];
      all.forEach(x => done.add(x));
      const word = x => { const l = x.closest('label') || (x.id && document.querySelector('label[for="' + CSS.escape(x.id) + '"]')) || x.parentElement.parentElement; return clean(l.innerText) || x.value; };
      add(all, box, e.type === 'radio' ? 'radio' : all.length > 1 ? 'many' : 'tick', label, all.map(word), required, all.some(x => x.checked) ? 'yes' : '');
    } else if (e.tagName === 'SELECT') add([e], box, 'select', label, [...e.options].map(o => clean(o.text)).filter((t, i) => i || !/select|choose|^$/i.test(t)), required, e.selectedIndex > 0 ? e.value : '');
    else if (e.type === 'file') add([e], box, 'file', label, [], required, e.files.length ? 'yes' : '');
    else if (e.getAttribute('role') === 'combobox') { const v = box && box.querySelector('.select__single-value'); add([e], box, 'combo', label, [], required, clean(v ? v.innerText : e.value)); }
    else add([e], box, e.tagName === 'TEXTAREA' ? 'long' : 'text', label, [], required, e.value);
  }
  return out;
}"""
# A robot check the person can see (the small badge in the corner doesn't count)
ROBOT = r"""() => [...document.querySelectorAll('iframe[src*="bframe"], iframe[src*="hcaptcha"][src*="challenge"], iframe[title*="challenge" i]')].some(f => { const r = f.getBoundingClientRect(); const s = getComputedStyle(f.parentElement.parentElement || f); return r.width > 200 && r.height > 200 && r.top > -50 && r.top < innerHeight && s.visibility !== 'hidden' && s.opacity !== '0'; })"""


def tell(task, state, words="", questions=()):
    if task.get("status_sink") is not None:
        task["status_sink"](state, words, list(questions), task)
        return
    # Dhruva reads these small files to show what is happening
    STATUS.mkdir(parents=True, exist_ok=True)
    path = STATUS / f"{task['number']}.json"
    draft = path.with_suffix(".new")
    draft.write_text(json.dumps({"v": VERSION, "state": state, "words": words, "questions": list(questions), "filled": task.get("filled", []), "docs": task.get("docs"), "at": time.time()}))
    os.chmod(draft, 0o600)
    draft.replace(path)
    if state == "sent":
        from mailer import tell_applied
        tell_applied(task.get("user"), task.get("job"))


def take_picture(page, task):
    # Browser screenshots are not persisted by the hosted worker.
    if task.get("status_sink") is not None:
        return
    # A picture of the form, so the person can look at it inside Dhruva
    path = STATUS / f"{task['number']}.jpg"
    try:
        page.screenshot(path=str(path), type="jpeg", quality=60, full_page=True, timeout=15000)
        os.chmod(path, 0o600)
    except Exception:
        path.unlink(missing_ok=True)


def menu_of(page, spot):
    # The choices of this one drop-down. Other lists on the page don't count
    number = spot.get_attribute("id")
    own = page.locator(f"[id^='react-select-{number}-option']:visible") if number else None
    return own if own and own.count() else page.locator("[role=option]:visible")


def read_menu(page, spot, wait):
    # Waits until the choices are there, because some lists come from the internet
    for _ in range(int(wait / 250)):
        page.wait_for_timeout(250)
        menu = menu_of(page, spot)
        words = [" ".join(text.split()) for text in menu.all_inner_texts()]
        if words and not all(re.match(r"loading|searching", word, re.I) for word in words):
            return menu, words
    return menu_of(page, spot), []


def close_menu(page, spot):
    # Emptying the box opens the list again, so Escape comes last. An open list would cover the next question
    if spot.input_value():
        spot.fill("")
    spot.press("Escape")
    page.wait_for_timeout(120)
    if spot.get_attribute("aria-expanded") == "true":
        spot.press("Tab")


def fill_combo(page, spot, label, facts, place, given=None):
    # Returns (the chosen answer or None, choices)
    spot.click()
    if spot.get_attribute("aria-expanded") == "false":
        spot.press("ArrowDown")
    is_place = bool(re.search(r"location|city", label, re.I))
    menu, choices = read_menu(page, spot, 500 if is_place else 1500)
    wanted = given if given is not None else answer_for(label, facts, place)
    choose = lambda options: given if given in options else pick_answer(label, options, {**facts, "own": {simple(label): given}} if given is not None else facts, place)
    chosen, first = choose(choices), choices
    if chosen is None and isinstance(wanted, str) and wanted and (not choices or len(choices) > 15):
        # A long list or a search box: type the first words, then look again
        spot.press_sequentially(wanted.split(",")[0], delay=30)
        menu, choices = read_menu(page, spot, 6000)
        page.wait_for_timeout(500)
        menu, choices = read_menu(page, spot, 500)
        chosen = choose(choices)
        if chosen is None and is_place:
            # "Jersey City, New Jersey" also fits "Jersey City, New Jersey, United States"
            parts = [part.strip().lower() for part in wanted.split(",")]
            fits = [option for option in choices if all(part in option.lower() for part in parts)]
            chosen = fits[0] if fits else None
    if chosen is None:
        close_menu(page, spot)
        return None, first
    menu.nth(choices.index(chosen)).click()
    page.wait_for_timeout(200)
    return chosen, choices


def write_one(page, field, task, given=None):
    """Writes one answer in the form. "given" = this exact answer, otherwise what the person saved.
    Returns (the answer or None, the choices)."""
    facts, place = task["facts"], task["place"]
    spot = lambda i=0: page.locator(f"[data-dhruva='{field['id']}-{i}']").first
    kind, label, options = field["kind"], field["label"], field["options"]
    if kind == "file":
        words = label.lower()
        if "cover" in words and not task["letter"]:
            make_letter(task)        # only when a form asks for one
        path = task["letter"] if "cover" in words else task["resume"] if re.search(r"resume|cv|résumé", words) else None
        supplied = given or facts.get("own", {}).get(simple(label))
        if isinstance(supplied, str):
            attachment = Path(supplied).resolve()
            folder = Path(task["resume"]).parent.joinpath("attachments").resolve()
            if attachment.is_relative_to(folder) and attachment.is_file():
                path = attachment
        if path:
            spot().set_input_files(path)
            page.wait_for_timeout(1800)
        return Path(path).name if path else None, options
    if kind in ("text", "long"):
        value = given if given is not None else answer_for(label, facts, place)
        if not isinstance(value, str) or not value or value == "Prefer not to say":
            return None, options
        numbers = re.findall(r"\d+(?:\.\d+)?", value.replace(",", ""))
        if re.search(r"\byear$", label.lower()) and re.search(r"\b(?:19|20)\d\d\b", value):
            value = re.search(r"\b(?:19|20)\d\d\b", value)[0]        # "01/21/2025" in a box for a year
        elif spot().get_attribute("type") == "number":
            if not numbers:
                return None, options
            value = max(numbers, key=float) if "$" in value else numbers[0]        # one number for pay: the pay the person hopes for
        if kind == "text":
            value = " ".join(value.splitlines())
        max_chars, max_words = text_limits(field)
        if length_problem(value, max_chars, max_words):
            return None, options
        widget = spot()
        widget.fill(value)
        page.wait_for_timeout(150)
        if widget.input_value() != value:
            # Some employer forms update their own state only from keyboard events.
            widget.fill("")
            widget.press_sequentially(value)
            page.wait_for_timeout(150)
        return (value if simple(widget.input_value()) == simple(value) else None), options
    if kind == "combo":
        return fill_combo(page, spot(), label, facts, place, given)
    if kind == "tick":
        if (given or facts["own"].get(simple(label))) != "Yes":
            return None, options
        spot().check(force=True)
        return "Yes", options
    if given is not None and all(one in options for one in (given if isinstance(given, list) else [given])):
        chosen = given
    else:
        chosen = pick_answer(label, options, {**facts, "own": {simple(label): given}} if given is not None else facts, place)
    if not chosen:
        return None, options
    if kind == "select":
        spot().select_option(label=chosen)
    else:
        for one in chosen if isinstance(chosen, list) else [chosen]:
            button = spot(options.index(one))
            if kind == "buttons":
                button.click()
                continue
            try:
                button.check(force=True, timeout=2000)
            except Exception:
                # Some sites hide the round button and listen only to the words next to it
                button.locator("xpath=ancestor::label[1]").first.click(timeout=2000)
                if not button.is_checked():
                    raise
    return chosen, options


def try_one(page, field, task, given=None):
    # One box that doesn't work must never stop the others
    try:
        return write_one(page, field, task, given)
    except Exception as error:
        if task.get("status_sink"):
            print("Hosted form field:", type(error).__name__, flush=True)
        else:
            print("box:", type(error).__name__, field["label"][:60], "|", str(error)[:120].replace("\n", " "), flush=True)
        try:
            page.keyboard.press("Escape")
        except Exception:
            pass
        return None, field["options"]


def note(task, label, value, **more):
    # What was written, to show the person. "from": saved = the person's own answer, draft = Gemini, agree = a promise
    line = {"label": label, "value": value if isinstance(value, str) else ", ".join(value), "from": "saved", **more}
    task["filled"] = [old for old in task["filled"] if old["label"] != label] + [line]


def application_rules(page):
    fields = page.evaluate(LOOK)
    relevant = [field for field in fields
                if re.search(AI_RULE, field["label"] + " " + field.get("help", ""), re.I)
                or personally(field)]
    blocked = [field for field in relevant if no_ai_rule(field) or personally(field)]
    return relevant, blocked


def rule_details(fields):
    return [{"label": field["label"], "help": field.get("help", ""), "links": field.get("links", [])}
            for field in fields]


def check_employer_rules(context, task):
    # Read the current employer form without filling or submitting it.
    tell(task, "filling", "Checking the employer’s application rules")
    page = context.new_page()
    try:
        page.set_default_timeout(WAIT)
        page.goto(task["form"], wait_until="domcontentloaded", timeout=45000)
        page.wait_for_selector("input[type=file], input[name=name], #first_name", state="attached", timeout=12000)
        page.wait_for_timeout(1500)
        relevant, blocked = application_rules(page)
        if blocked:
            tell(task, "skip", "The employer’s form contains a restriction on AI assistance or requires personal completion.", rule_details(blocked))
        else:
            tell(task, "policy_clear", "The current form does not contain an explicit restriction detected by Dhruva. Review any listed rules before continuing.", rule_details(relevant))
    except Exception:
        tell(task, "skip", "Dhruva could not read the current employer form. No application was submitted.")
    finally:
        page.close()


def fill_form(page, task):
    """1. Writes everything the person already told us. 2. Lets Gemini answer the rest from the resume.
    3. Prepares the promises. The person sees 2 and 3 before anything is sent. Returns the questions only the person can answer."""
    task.setdefault("filled", [])
    _, blocked = application_rules(page)
    if blocked:
        task["no_ai"] = rule_details(blocked)
        return []
    seen, left = {line["label"] for line in task["filled"]}, []
    for _ in range(3):        # an answer can open a new question, so look again
        fresh = [field for field in page.evaluate(LOOK) if field["label"] and field["label"] not in seen]
        if not fresh:
            break
        for field in fresh:
            seen.add(field["label"])
            if field["value"]:
                continue
            answer, choices = try_one(page, field, task)
            if answer:
                note(task, field["label"], answer)
            elif field["required"]:
                left.append({**field, "options": choices[:120], "many": field["kind"] == "many"})

    _, blocked = application_rules(page)
    if blocked:
        task["no_ai"] = rule_details(blocked)
        return []
    missing, open_ones = [], []
    for field in left:
        if personally(field) or field["kind"] == "file" or (field["kind"] != "long" and re.search(AI_RULE, field["label"], re.I) and re.search(r"policy|disclos|acknowledg|did you use|have you used", field["label"], re.I)):
            missing.append(question(field))
            continue
        saved = task["facts"].get("own", {}).get(simple(field["label"]))
        if saved is not None:
            max_chars, max_words = text_limits(field)
            warning = "The employer form did not accept your saved answer. Review it and try again."
            # Compress a confirmed narrative automatically if the employer requires a shorter answer.
            if length_problem(saved, max_chars, max_words) and field["kind"] in ("text", "long"):
                from tailor import shorten_form_answer
                shorter, error = shorten_form_answer(saved, max_chars, task["user"], field["label"], max_words, field.get("help", ""))
                if error is None:
                    written, _ = try_one(page, field, task, shorter)
                    if written:
                        note(task, field["label"], written)
                        task["facts"]["own"][simple(field["label"])] = written
                        continue
                saved = shorter
                warning = error or length_problem(shorter, max_chars, max_words) or warning
            q = question(field, saved, warning)
            q["retry"] = True
            missing.append(q)
            continue
        answer, sure = propose(field, task["facts"])
        source = {}
        if answer is None and is_promise(field) and not only_me(field):
            answer, sure, source = agree_with(field, task["facts"]), True, {"from": "agree", "help": field["help"], "links": field["links"]}
        if answer is None and len(field["options"]) == 1 and not is_promise(field):
            answer, sure = field["options"][0], True
        max_chars, max_words = text_limits(field)
        reason = None
        if answer is not None and sure and length_problem(answer, max_chars, max_words) and field["kind"] in ("text", "long"):
            from tailor import shorten_form_answer
            answer, reason = shorten_form_answer(answer, max_chars, task["user"], field["label"], max_words, field.get("help", ""))
        written = try_one(page, field, task, answer)[0] if answer is not None and sure and not reason else None
        if written:
            note(task, field["label"], written, **source)
        elif answer is not None or is_promise(field) or field["kind"] == "tick" or about_you(field):
            missing.append(question(field, answer, reason))
        else:
            open_ones.append(field)
    if open_ones:
        tell(task, "filling", "Answering the company's questions")
        from tailor import answer_form        # only needed here, and it takes a second to load
        answers, problem = answer_form(open_ones, task["facts"], task["job"], task["user"])
        if problem:
            print("Gemini:", problem, flush=True)
            # Preserve the form and ask for input in Dhruva instead of losing the entire application.
            return missing + [question(field, warning=problem) for field in open_ones]
        for i, field in enumerate(open_ones):
            answer, warning, sure = answers.get(i, (None, None, False))
            # answer_form has already verified the answer against the employer's limits.
            max_chars, max_words = text_limits(field)
            problem = length_problem(answer, max_chars, max_words)
            written = try_one(page, field, task, answer)[0] if answer and sure and not problem else None
            if written:
                note(task, field["label"], written, **{"from": "draft", "kind": field["kind"], "options": field["options"], "many": field["many"], "max_chars": max_chars, "max_words": max_words, "help": field.get("help", "")})
            else:
                missing.append(question(field, answer, problem or warning))
    return missing


class NoGemini(Exception):
    pass


class DocumentNeedsReview(NoGemini):
    def __init__(self, part, draft, message):
        super().__init__(message)
        self.part = part
        self.draft = draft or ""


def show_document_issue(task, error):
    tell(task, "document", str(error), [{"part": error.part, "draft": error.draft}])



def save_private(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    os.chmod(path, 0o600)


def match_of(task):
    from skills import match_resume_to_job
    return match_resume_to_job(task["facts"]["resume_text"], task["job"]["description"])


def make_resume(task):
    from docx_export import resume_to_docx_bytes
    from tailor import tailor_resume
    own = task["facts"]["resume_text"]
    existing = (task.get("docs") or {}).get("resume")
    if existing:
        save_private(Path(task["resume"]), resume_to_docx_bytes(existing))
        return
    try:
        text, problems, _ = tailor_resume(own, task["job"], match_of(task), task["user"])
    except Exception as error:
        text, problems = None, [type(error).__name__]
    if text and not problems and len(text) > len(own) * 0.5:
        save_private(Path(task["resume"]), resume_to_docx_bytes(text))
        task["docs"] = {**(task.get("docs") or {}), "resume": text}
    else:
        raise DocumentNeedsReview("resume", text or own, "I could not prepare a checked tailored resume. " + " ".join(problems))


def make_letter(task):
    from docx_export import letter_to_docx_bytes
    from tailor import write_letter
    facts, email = task["facts"], None
    existing = task.get("docs") or {}
    letter, email = existing.get("letter"), existing.get("email")
    if not letter:
        from tailor import plain_letter
        try:
            letter, email, problems = write_letter(facts["resume_text"], task["job"], match_of(task), task["user"])
        except Exception as error:
            letter, problems = None, [type(error).__name__]
        if not letter or problems:
            draft = letter or plain_letter(facts["resume_text"], task["job"], facts.get("name", ""))
            raise DocumentNeedsReview("letter", draft, "I could not prepare a checked cover letter. " + " ".join(problems))
    path = Path(task["resume"]).with_name(Path(task["resume"]).name.replace("Resume", "Cover_Letter"))
    save_private(path, letter_to_docx_bytes(letter))
    task["letter"] = str(path)
    task["docs"] = {**(task.get("docs") or {}), "letter": letter, "email": email}


def make_documents(task):
    make_resume(task)
    make_letter(task)


def same(field, wrote):
    # Is the answer really in its own box? Phones and long lists may be shown in another form
    now, want = simple(field["value"]), simple(wrote)
    if field["kind"] in ("text", "long"):
        digits = [re.sub(r"\D", "", x) for x in (field["value"], wrote)]
        return now == want or (len(digits[1]) > 6 and digits[0][-7:] == digits[1][-7:])
    return field["kind"] != "combo" or not now or now in want or want in now


def verify(page, task):
    # Reads the whole form again. A wrong box is written once more, and if it's still wrong the person gets to see it
    wrote = {line["label"]: line["value"] for line in task["filled"]}
    bad = lambda: [field for field in page.evaluate(LOOK) if field["label"] in wrote and not same(field, wrote[field["label"]])]
    for field in bad():
        try_one(page, field, task, wrote[field["label"]])
    left = bad()
    for field in left:
        print("wrong box:", field["label"][:60], flush=True)
        task["filled"] = [line for line in task["filled"] if line["label"] != field["label"]]
    questions = []
    for field in left:
        if field["required"]:
            q = question({**field, "many": field["kind"] == "many"}, wrote[field["label"]], "The employer did not retain this answer. Please check it.")
            q["retry"] = True
            questions.append(q)
    return questions


def question(field, answer=None, warning=None):
    # Something the person must see. "suggest" = Dhruva's own answer, so one tap on Confirm is enough
    kind = field["kind"] if field["kind"] in ("tick", "file", "long") else "choice" if field["options"] else "text"
    if kind == "text" and isinstance(answer, str) and len(answer) > 120:
        kind = "long"
    max_chars, max_words = text_limits(field)
    return {"label": field["label"], "help": field["help"], "links": field["links"], "kind": kind, "many": field["many"], "options": field["options"], "suggest": answer, "warning": warning,
            "self": personally(field), "legal": only_me(field), "max_chars": max_chars, "max_words": max_words}


def change(page, task, changes):
    # Writes the person's own words over what is in the form. Returns the questions that did not work
    wrong = []
    for field in page.evaluate(LOOK):
        if field["label"] in changes:
            given = changes.pop(field["label"])
            if field["kind"] == "many":
                for i in range(len(field["options"])):
                    page.locator(f"[data-dhruva='{field['id']}-{i}']").first.uncheck(force=True)
            field["many"] = field["kind"] == "many"
            max_chars, max_words = text_limits(field)
            if length_problem(given, max_chars, max_words) and field["kind"] in ("text", "long"):
                from tailor import shorten_form_answer
                given, _ = shorten_form_answer(given, max_chars, task["user"], field["label"], max_words, field.get("help", ""))
            answer, choices = try_one(page, field, task, given)
            if answer:
                note(task, field["label"], answer)
                task["facts"].setdefault("own", {})[simple(field["label"])] = given
            else:
                item = question({**field, "options": choices[:120]}, given, length_problem(given, max_chars, max_words))
                item["retry"] = True
                wrong.append(item)
    return wrong


def was_sent(page):
    if re.search(r"/(?:confirmation|thanks)\b", page.url):
        return True
    words = page.locator("body").inner_text(timeout=4000)
    return bool(re.search(SENT, words, re.I)) and page.locator("input[type=file]").count() == 0


REFUSED = r"flagged as (?:possible |potential )?spam|(?:could not|couldn.t) (?:submit|be submitted)|submission (?:failed|was blocked)"
CODE = "input[id^='security-input'], input[name*='security_code']"
# Red error words the form shows after pressing Submit
ERRORS = r"""() => [...document.querySelectorAll('[id$="-error"], [class*="error-message" i], [role="alert"], .helper-text--error')].filter(e => e.offsetWidth && e.innerText.trim()).map(e => e.innerText.trim().replace(/\s+/g, ' ').slice(0, 120)).filter((x, i, a) => a.indexOf(x) === i).slice(0, 4)"""


def repair_length_errors(page, task, invalid, errors):
    """Correct an explicitly rejected text length before asking the applicant."""
    from tailor import shorten_form_answer
    repaired = False
    remaining = []
    recorded = {line["label"]: line for line in task["filled"]}
    for field in invalid:
        original = recorded.get(field["label"])
        if not original or field["kind"] not in ("text", "long"):
            remaining.append(field)
            continue
        constraint = dict(field)
        # A single invalid field can be paired with a global validation message.
        if len(invalid) == 1:
            constraint["error"] = " ".join([field.get("error", ""), *errors])
        max_chars, max_words = text_limits(constraint)
        if not length_problem(original["value"], max_chars, max_words):
            remaining.append(constraint)
            continue
        shorter, error = shorten_form_answer(original["value"], max_chars, task["user"], field["label"], max_words, field.get("help", ""))
        if error:
            remaining.append(constraint)
            continue
        written, _ = try_one(page, constraint, task, shorter)
        if not written:
            remaining.append(constraint)
            continue
        source = {key: value for key, value in original.items() if key not in ("label", "value", "max_chars", "max_words")}
        note(task, field["label"], written, max_chars=max_chars, max_words=max_words, **source)
        repaired = True
    return repaired, remaining


def send(page, task, length_retry=True):
    if task.get("before_submit"):
        task["before_submit"](page, task)
    if task.get("schedule_deadline"):
        from scheduler import permitted
        if not permitted(task["user"], task["schedule_deadline"], task["schedule_id"]):
            return tell(task, "check", "The scheduled window ended or automatic sending was paused. Review and send when ready.")
    button = page.locator("#btn-submit, button.ashby-application-form-submit-button, button[type=submit]:visible").filter(has_text=re.compile("submit|apply", re.I)).last
    button.click()
    for second in range(30):
        page.wait_for_timeout(1000)
        if was_sent(page):
            take_picture(page, task)
            return tell(task, "sent", "The company's page said your application arrived.")
        if page.locator(CODE).count():
            return tell(task, "code", "The company emailed you a code. Type it here.")
        if page.evaluate(ROBOT):
            return tell(task, "robot", "The company wants to check that you're human. Only you can do that.")
        if re.search(REFUSED, page.locator("body").inner_text(timeout=4000), re.I):
            take_picture(page, task)
            return tell(task, "failed", "The company's page did not accept it from Dhruva. Dhruva paused this application because the employer refused the submission.")
        if second <= 4:
            continue
        errors = page.evaluate(ERRORS)
        fields = page.evaluate(LOOK)
        invalid = [field for field in fields if field.get("label") and field.get("invalid")]
        if errors or invalid:
            if invalid and length_retry:
                repaired, invalid = repair_length_errors(page, task, invalid, errors)
                if repaired and not invalid:
                    tell(task, "filling", "Adjusted the answers to the employer’s character limit")
                    return send(page, task, length_retry=False)
            take_picture(page, task)
            if invalid:
                questions = []
                recorded = {line["label"]: line["value"] for line in task["filled"]}
                for field in invalid:
                    q = question({**field, "many": field["kind"] == "many"}, recorded.get(field["label"]) or field.get("value"), field.get("error") or " ".join(errors))
                    q["retry"] = True
                    questions.append(q)
                return tell(task, "ask", "The form needs a correction.", questions)
            if errors:
                return tell(task, "unsure", "The form reported: " + " ".join(errors))
    take_picture(page, task)
    tell(task, "unsure", "Submit was pressed, but the page didn't say that it arrived. Check your email before you try again.")


def type_code(page, task, code):
    # The person typed the code from their own email into Dhruva
    boxes = page.locator(CODE)
    if boxes.count() == 0:
        return tell(task, "failed", "The form was closed. Please try again.")
    if boxes.count() == 1:
        boxes.first.fill(code)
    else:
        for i, letter in enumerate(code[:boxes.count()]):
            boxes.nth(i).fill(letter)
    page.wait_for_timeout(500)
    send(page, task)


def do_task(context, task):
    tell(task, "filling", "Opening the form")
    page = context.new_page()
    page.set_default_timeout(WAIT)
    target = task["form"]
    if not task.get("status_sink"):
        target = target.replace("https://job-boards.greenhouse.io", os.getenv("DHRUVA_FORM_TEST") or "https://job-boards.greenhouse.io")
    page.goto(target, wait_until="domcontentloaded", timeout=45000)
    if task.get("validate_page"):
        task["validate_page"](page)
    try:
        page.wait_for_selector("input[type=file], input[name=name], #first_name", state="attached", timeout=12000)
    except Exception:
        take_picture(page, task)
        tell(task, "failed", "The form didn't open. The job may be closed.")
        return page
    page.wait_for_timeout(1500)
    tell(task, "filling", "Filling in your answers")
    finish(page, task)
    return page


def finish(page, task):
    if task.get("validate_page"):
        task["validate_page"](page)
    try:
        after(page, task, fill_form(page, task))
    except NoGemini as problem:
        tell(task, "failed", f"Not sent. {problem} Press Try again in a few minutes.")


def after(page, task, missing):
    # What happens when the form is filled in
    look = [line for line in task["filled"] if line.get("warning") or (line["from"] == "agree" and not (task.get("agree") and ordinary(line)))]
    if task.get("no_ai"):
        return tell(task, "skip", "The employer has a restriction on AI assistance or personal completion. Dhruva paused the application.", task["no_ai"])
    labels = {q["label"] for q in missing}
    missing = missing + [q for q in verify(page, task) if q["label"] not in labels]
    if task["show"]:
        words = "The form is open in a Chrome window. " + ("Still empty: " + "; ".join(q["label"][:60] for q in missing) + ". Fill that in, read" if missing else "Read") + " everything, then press Submit there."
        tell(task, "window", words)
    elif missing:
        tell(task, "ask", "Please confirm", missing)
    elif look or not task["send"]:
        take_picture(page, task)
        tell(task, "check", "Everything is filled in. Read it, then press Send it.")
    else:
        send(page, task)


def next_task(line, workers):
    # Takes every new job out of the folder (the files hold your details, so they don't stay on the disk).
    # Resumes are written two at a time while other forms are being filled in
    for path in sorted(QUEUE.glob("*.json"), key=lambda p: p.stat().st_mtime):
        task = json.loads(path.read_text())
        path.unlink()
        if task.get("do", "fill") == "fill":
            line[:] = [old for old in line if old["number"] != task["number"]]
            task["ready"] = workers.submit(make_documents, task)
            line.append(task)
        elif task["do"] == "close" and any(old["number"] == task["number"] for old in line):
            line[:] = [old for old in line if old["number"] != task["number"]]
        else:
            line.insert(0, task)        # a code, an answer or a stop goes first
    if not line:
        return None
    # First what needs no waiting, then the oldest one
    chosen = next((task for task in line if "ready" not in task or task["ready"].done()), None)
    if chosen is None:
        return None
    line.remove(chosen)
    ready = chosen.pop("ready", None)
    if ready:
        try:
            ready.result()
        except DocumentNeedsReview as problem:
            show_document_issue(chosen, problem)
            return None
        except NoGemini as problem:
            tell(chosen, "failed", f"{problem} Nothing was submitted.")
            return None
        except Exception:
            tell(chosen, "failed", "Could not prepare both documents. Nothing was submitted.")
            return None
    return chosen


def main():
    from playwright.sync_api import sync_playwright
    QUEUE.mkdir(parents=True, exist_ok=True)
    # Helpers from before an update don't know the rule below, so stop them first
    try:
        found = subprocess.run(["pgrep", "-f", str(Path(__file__).resolve())], capture_output=True, text=True).stdout.split()
        for number in found:
            if int(number) not in (os.getpid(), os.getppid()):
                os.kill(int(number), signal.SIGTERM)
    except (OSError, ValueError):
        pass
    # Only one helper at a time. A second one would open the same forms and mix them up
    lock = open(HOME / "lock", "w")
    for _ in range(20):
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except OSError:
            time.sleep(1)        # an older one is just closing
    else:
        return
    signal.signal(signal.SIGTERM, lambda *_: sys.exit())        # so Chrome is closed properly too
    ALIVE.write_text(f"{os.getpid()} {VERSION}")
    pages, chromes, line, quiet = {}, {}, [], time.time()
    workers = ThreadPoolExecutor(2)
    no_window = bool(os.getenv("DHRUVA_HEADLESS"))        # only for tests

    with sync_playwright() as play:
        def chrome(show):
            # Two Chromes: one works in the background, one opens a window when the person has to do something
            name = "window" if show else "hidden"
            if name in chromes:
                try:
                    chromes[name].pages[0].evaluate("1") if chromes[name].pages else chromes[name].new_page()
                except Exception:
                    # The person closed the window. Chrome itself still runs on a Mac, so close it before a new one starts
                    try:
                        chromes[name].close()
                    except Exception:
                        pass
                    chromes.pop(name)
            if name not in chromes:
                visible = show and not no_window
                for folder in (f"chrome-{name}", f"chrome-{name}", f"chrome-{name}-{os.getpid()}"):
                    try:
                        chromes[name] = play.chromium.launch_persistent_context(str(HOME / folder), channel="chrome", headless=not visible, viewport=None if visible else {"width": 1280, "height": 1000})
                        break
                    except Exception as error:
                        print("chrome:", str(error)[:120], flush=True)        # an old one still uses this folder: wait, then take a new folder
                        time.sleep(2)
            return chromes[name]

        def close(number):
            old = pages.pop(number, None)
            try:
                if old and not old[1].is_closed():
                    old[1].close()
            except Exception:
                pass

        try:
            while time.time() - quiet < KEEP_OPEN:
                task = next_task(line, workers)
                if task:
                    number, do = task["number"], task.get("do", "fill")
                    try:
                        if do == "close":
                            close(number)
                        elif do == "check_policy":
                            check_employer_rules(chrome(False), task)
                        elif do in ("send", "code", "answer"):
                            closed = number not in pages or pages[number][1].is_closed()
                            if closed and task.get("again"):
                                task = task["again"]
                                make_documents(task)
                                pages[number] = (task, do_task(chrome(task["show"]), task))
                            elif closed:
                                tell(task, "failed", "The form was closed after a while. Press Try again, your answers are saved.")
                            else:
                                old, page = pages[number]
                                # An explicit answer, verification or confirmation is a manual continuation.
                                old.pop("schedule_deadline", None)
                                tell(old, "filling", "Writing your answers" if do == "answer" else "Sending")
                                wrong = change(page, old, task.get("changes") or {})
                                if wrong:
                                    tell(old, "ask", "The form did not take this answer. Please choose again:", wrong)
                                elif do == "answer":
                                    finish(page, old)
                                else:
                                    send(page, old) if do == "send" else type_code(page, old, task["code"])
                        else:
                            close(number)
                            pages[number] = (task, do_task(chrome(task["show"]), task))
                    except DocumentNeedsReview as problem:
                        show_document_issue(task, problem)
                    except NoGemini as problem:
                        tell(pages[number][0] if number in pages else task, "failed", str(problem))
                    except Exception as error:
                        print(type(error).__name__, str(error)[:300], flush=True)
                        current = pages[number][0] if number in pages else task
                        if number in pages:
                            take_picture(pages[number][1], current)
                        tell(current, "failed", "The background form encountered a technical problem. Dhruva saved your answers. Open the recovery dialog to continue.")

                    quiet = time.time()
                    continue
                quiet = time.time() if line else quiet
                # The person may finish a form in the window: notice when the company says thank you
                for number, (task, page) in list(pages.items()):
                    try:
                        state = json.loads((STATUS / f"{number}.json").read_text())["state"]
                        if page.is_closed():
                            pages.pop(number)
                            if state == "window":
                                tell(task, "failed", "The Chrome window was closed before the form was sent.")
                        elif state in ("window", "robot") and was_sent(page):
                            tell(task, "sent", "The company's page said your application arrived.")
                            quiet = time.time()
                        elif state in ("sent", "failed"):
                            close(number)
                    except FileNotFoundError:
                        close(number)        # Dhruva cleared this job
                    except Exception as error:
                        print("look:", type(error).__name__, flush=True)        # try again in a moment, never close a good form
                open_page = next((page for box in chromes.values() for page in box.pages if not page.is_closed()), None)
                open_page.wait_for_timeout(700) if open_page else time.sleep(0.7)
        finally:
            workers.shutdown(wait=False, cancel_futures=True)
            if ALIVE.exists() and ALIVE.read_text().split()[:1] == [str(os.getpid())]:
                ALIVE.unlink()


if __name__ == "__main__":
    main()
