"""An application kit: everything for one job (resume, cover letter, email, answers) and where it stands."""
import hashlib
import html
import os
import re
from datetime import datetime, timezone
from urllib.parse import quote, urlsplit
from zoneinfo import ZoneInfo
import streamlit as st
from account import delete_application, load_answers, load_applications, save_application
import sender
from form_answers import form_link
from docx_export import letter_to_docx_bytes, resume_to_docx_bytes, safe_filename
from skills import match_resume_to_job
from tailor import write_letter
from question_list import BASIC, MORE, is_answered, is_asked, show_answer

WORD_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
STEPS = ["Saved", "Ready", "Applied", "Interview", "Offer", "Closed"]
COLORS = {"Saved": ("#FDF2F8", "#9D174D"), "Ready": ("#EEF2FF", "#3730A3"), "Applied": ("#E0F2FE", "#075985"), "Interview": ("#FEF3C7", "#92400E"), "Offer": ("#D1FAE5", "#065F46"), "Closed": ("#F1F5F9", "#475569")}
# These addresses are in job posts for other reasons, so they are not recruiters
NOT_RECRUITERS = ("accommod", "privacy", "legal", "noreply", "no-reply", "support", "security", "press", "abuse", "disab", "dpo", "gdpr", "example.")

KIT_CSS = """
<style>
.kit-co { font-size: 0.85rem; font-weight: 700; color: #4338CA; } .kit-job { font-family: 'Fraunces', Georgia, serif; font-size: 1.35rem; font-weight: 700; color: #0F172A; line-height: 1.25; margin: 0.15rem 0 0.25rem; overflow-wrap: anywhere; }
.kit-line { color: #475569; font-size: 0.95rem; line-height: 1.6; } .kit-line b { color: #0F172A; font-weight: 600; }
.kit-tag { display: inline-block; border-radius: 999px; padding: 0.22rem 0.8rem; font-size: 0.85rem; font-weight: 700; }
.track-top { display: grid; grid-template-columns: repeat(6, 1fr); gap: 0.8rem; margin: 0.4rem 0 1.2rem; }
.track-top div { background: #FFFFFF; border: 1px solid #E2E6F0; border-radius: 16px; padding: 0.9rem 1.1rem; color: #475569; } .track-top b { display: block; font-family: 'Fraunces', Georgia, serif; font-size: 1.9rem; line-height: 1.1; color: #0F172A; }
[class*="st-key-kit_box_"] { background: #FFFFFF; border-radius: 18px; }
@media (max-width: 760px) { .track-top { grid-template-columns: repeat(2, 1fr); } }
</style>
"""


def today():
    # The visitor's own date, not the server's
    try:
        zone = ZoneInfo(st.context.timezone)
    except Exception:
        zone = timezone.utc
    return datetime.now(zone).date().isoformat()


def nice_date(day):
    date = datetime.fromisoformat(day)
    return f"{date:%b} {date.day}, {date.year}"


def find_recruiter(description):
    # A contact address written in the job post itself, or None. We never guess one
    for found in re.finditer(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", description):
        around = description[max(0, found.start() - 160):found.end() + 60].lower()
        if re.search(r"\b(?:recruit\w*|talent acquisition|hiring team)\b", around) and not any(word in around for word in NOT_RECRUITERS):
            return found[0].rstrip(".")
    return None


def find_salary(description):
    # "$120,000 - $150,000", "$120K–$150K" or "$60 - $75 per hour", exactly as the company wrote it
    amount = r"\$\s?\d{2,3}(?:,\d{3}|(?:\.\d+)?\s?[kK]|\.\d{2})?"
    found = re.search(rf"{amount}\s*(?:USD)?\s*(?:-|–|—|to|and)\s*{amount}(?:\s*(?:per|an|/)\s*(?:hour|hr|year))?", description)
    return re.sub(r"\s+", " ", found[0]).strip() if found else None


def new_kit(result):
    # Turns one search result into a tracker entry
    job, match = result["job"], result["match"]
    return {
        "url": job["url"], "company": job["company"], "title": job["title"], "place": job.get("location") or "",
        "salary": find_salary(job["description"]), "recruiter": find_recruiter(job["description"]),
        "description": job["description"][:8000], "match": match["match_percent"], "fit": result["fit"],
        "form": form_link(job), "read": False, "own": {}, "status": "Ready", "dates": {"Ready": today()}, "resume": None, "letter": None, "email": None, "warnings": [], "notes": "", "posted": job.get("posted") or "", "sent_answers": None,
    }


def kit_line(kit):
    background, ink = COLORS[kit["status"]]
    since = kit["dates"].get(kit["status"])
    applied = kit["dates"].get("Applied")
    facts = [f"Salary <b>{html.escape(kit['salary'] or 'not listed')}</b>", f"Recruiter email <b>{html.escape(kit['recruiter'] or 'No recruiter contact listed')}</b>", f"Skill match <b>{kit['match']}%</b>"]
    if applied:
        facts.append(f"Applied <b>{nice_date(applied)}</b>")
    return (
        f"<div class='kit-co'>{html.escape(kit['company'])}</div><div class='kit-job'>{html.escape(kit['title'])}</div>"
        f"<div class='kit-line'>{html.escape(kit['place'] or 'Place not listed')}</div><div class='kit-line'>{' · '.join(facts)}</div>"
        f"<div style='margin:0.6rem 0 0.9rem'><span class='kit-tag' style='background:{background};color:{ink}'>{kit['status']}{' since ' + nice_date(since) if since else ''}</span></div>"
    )


def change_status(user, kit, status):
    if status and status != kit["status"]:
        kit["status"] = status
        kit["dates"][status] = today()
        save_application(user, kit)


def set_status(user, kit, key):
    change_status(user, kit, st.session_state[key])


def mark_read(user, kit, key):
    kit["read"] = st.session_state[key]
    save_application(user, kit)


def mark_applied(user, kit, filled=None):
    kit["status"] = "Applied"
    kit["dates"]["Applied"] = today()
    if filled:
        kit["sent_answers"] = filled        # what Dhruva wrote in the form, to look back at before an interview
    save_application(user, kit)


def harvest(user, kits):
    # Looks which applications the helper has sent, and moves them to Applied. Returns their company names
    sent = []
    for kit in kits:
        if kit["status"] in ("Ready", "Saved"):
            now = sender.progress(number_for(kit["url"], user), user)
            if now and now["state"] == "sent":
                kit["proof"] = True        # the company's own page said that it arrived
                _ = kit.pop("by_hand", None)
                kit.update({key: words for key, words in (now.get("docs") or {}).items() if words})        # the resume and letter that were really sent
                mark_applied(user, kit, now.get("filled"))
                sender.clear(number_for(kit["url"], user))
                sent.append(kit["company"])
    return sent


def unsend(user, kit):
    # It was marked as sent, but it never went out. Put it back in the line of jobs that wait
    kit["status"] = "Ready"
    kit["dates"].pop("Applied", None)
    kit["dates"].setdefault("Ready", today())
    kit["sent_answers"] = None
    _ = kit.pop("by_hand", None)
    save_application(user, kit)
    sender.mark_unsent(number_for(kit["url"], user))


def repair_box(user):
    # Jobs that say "Applied" although Dhruva has no record of sending them
    odd = [kit for kit in load_applications(user) if kit["status"] == "Applied" and not kit.get("sent_answers") and not kit.get("proof") and not kit.get("by_hand") and kit["resume"]]
    if not odd:
        return
    with st.container(border=True):
        st.markdown(f"**Dhruva has no record of sending {'these ' + str(len(odd)) + ' jobs' if len(odd) > 1 else 'this job'}.** They were only marked as sent.")
        names = {number_for(kit["url"], user): f"{kit['company']}, {kit['title'][:34]}" for kit in odd}
        mine = st.pills("Tap only the ones that you submitted yourself on the company's website", list(names), format_func=names.get, selection_mode="multi", key="repair_mine")
        if st.button("Correct my list", type="primary", key="repair_go"):
            for kit in odd:
                if number_for(kit["url"], user) in mine:
                    kit["by_hand"] = True
                    save_application(user, kit)
                else:
                    unsend(user, kit)
            st.session_state["apply_go"] = "Applications"
            st.switch_page("views/apply.py")


def can_send(kit):
    # Not sent yet. A saved job uses the person's own resume
    return kit["status"] == "Saved" or (kit["status"] == "Ready" and bool(kit["resume"]))


def start_apply(user, kits):
    # Sends these jobs to the helper, and opens the Applications list to watch
    st.session_state["apply_go"] = "Applications"
    problems = st.session_state.setdefault("apply_problems", [])
    if sender.why_not():
        problems.append("Nothing was sent yet. Please turn on Auto Apply first, then press Apply again.")
    else:
        ready = []
        for kit in kits:
            kit["form"] = sender.find_form(kit)
            if not kit["resume"]:
                kit.update(resume=st.session_state.get("resume_text"), read=True)
            if not kit["form"]:
                problems.append(f"{kit['company']}: Dhruva can't fill in this company's form, or the job is closed. Please use the job post.")
            elif kit["resume"]:
                kit["status"] = "Ready"
                kit["dates"].setdefault("Ready", today())
                ready.append(kit)
        if ready:
            from scheduler import queue_manual
            queue_manual(user, ready)
    st.switch_page("views/apply.py")


def apply_button(user, kit, number, where):
    if not can_send(kit):
        return
    if sender.progress(number):
        st.button("On its way", disabled=True, width="stretch", key=f"go_{where}_{number}")
    elif st.button("Apply for me", type="primary", width="stretch", key=f"go_{where}_{number}", disabled=not kit.get("read") and kit["status"] != "Saved"):
        with st.spinner("Finding the company's form"):
            start_apply(user, [kit])


def keep_field(user, kit, field, key):
    kit[field] = st.session_state[key].strip() or ({"recruiter": None}.get(field, ""))
    save_application(user, kit)


def answers_text(user):
    # The saved answers in one block, ready to copy into the company's form
    answers = load_answers(user)
    lines = [f"{q['short']}: {show_answer(q, answers)}" for q in BASIC + MORE if q["kind"] != "optional" and is_asked(q, answers) and is_answered(q, answers)]
    return "\n".join(lines)


def number_for(url, user=None):
    """Keep existing Mac IDs; isolate hosted application IDs by authenticated account."""
    if os.getenv("K_SERVICE") or os.getenv("DHRUVA_HOSTED") == "1":
        if not user:
            raise ValueError("An authenticated account is required for a hosted application")
        return hashlib.sha256(f"{user}\0{url}".encode()).hexdigest()[:32]
    return hashlib.sha256(url.encode()).hexdigest()[:12]


def letter_box(user, kit, number):
    if kit["letter"]:
        st.text_area("Your cover letter for this job", kit["letter"], height=360, key=f"letter_{number}", on_change=keep_field, args=(user, kit, "letter", f"letter_{number}"))
    else:
        st.caption("No cover letter for this job yet.")


def email_box(user, kit, number):
    st.text_input("Recruiter's email", kit["recruiter"] or "", placeholder="Add a verified recruiter or hiring-team address", key=f"rec_{number}", on_change=keep_field, args=(user, kit, "recruiter", f"rec_{number}"))
    if not kit["email"]:
        st.caption("No email for this job yet.")
        return
    st.text_area("Your email", kit["email"], height=220, key=f"mail_{number}", on_change=keep_field, args=(user, kit, "email", f"mail_{number}"))
    if kit["recruiter"] and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", kit["recruiter"]):
        subject = quote(f"Application for {kit['title']}")
        st.link_button("Open it in my mail app", f"mailto:{quote(kit['recruiter'], safe='@')}?subject={subject}&body={quote(kit['email'])}")
        st.caption("Your mail app opens with the email written. Attach your resume, read it, then press Send yourself.")


def write_again(user, kit, number):
    # A fresh letter and email from Gemini for this job
    job = {"title": kit["title"], "company": kit["company"], "description": kit["description"]}
    letter, email, problems = write_letter(st.session_state["resume_text"], job, match_resume_to_job(st.session_state["resume_text"], kit["description"]))
    if letter is None:
        return " ".join(problems)
    kit["read"] = False
    kit.update(letter=letter, email=email, warnings=[w for w in kit["warnings"] if not w.startswith("Letter")] + [f"Letter: {p}" for p in problems])
    save_application(user, kit)
    for old in (f"letter_{number}", f"mail_{number}"):
        _ = st.session_state.pop(old, None)
    return None


def pair(line):
    # Older applications saved [question, answer], newer ones also say where the answer came from
    return (line["label"], line["value"]) if isinstance(line, dict) else line


def filled_html(filled):
    # The company's questions with the answers that were written
    return "<div>" + "".join(f"<div class='kit-line' style='padding:0.3rem 0;border-bottom:1px solid #EEF0F6'>{html.escape(label)}<br><b>{html.escape(value)}</b></div>" for label, value in map(pair, filled)) + "</div>"


def manual_application_links(kit, where, user):
    """Open the actual saved employer form or job posting without changing its status."""
    number = number_for(kit["url"], user)
    post = kit.get("url") or ""
    form = sender.form_of(kit) or ""
    def valid(url):
        try:
            parsed = urlsplit(url)
            return parsed.scheme == "https" and bool(parsed.hostname)
        except (TypeError, ValueError):
            return False
    if valid(form):
        st.link_button("Open company application", form, icon=":material/open_in_new:",
                       key=f"manual_form_{where}_{number}", width="stretch")
    if valid(post) and post != form:
        st.link_button("Open original job posting" if valid(form) else "Open company website to apply",
                       post, icon=":material/open_in_new:", key=f"manual_post_{where}_{number}", width="stretch")


def show_kit(user, kit, number, opened=False):
    # One job: the facts on top, the documents inside
    with st.container(border=True, key=f"kit_box_{number}"):
        left, right = st.columns([2.2, 1], gap="large")
        with left:
            st.markdown(kit_line(kit), unsafe_allow_html=True)
        with right:
            st.link_button("Open the job post", kit["url"], width="stretch")
            st.selectbox("Where it stands", STEPS, index=STEPS.index(kit["status"]), key=f"status_{number}_{kit['status']}", on_change=set_status, args=(user, kit, f"status_{number}_{kit['status']}"))

            if kit.get("read") or kit["status"] == "Saved":
                apply_button(user, kit, number, "top")

        with st.expander("Resume, cover letter, email and notes", expanded=opened):
            for warning in kit["warnings"]:
                st.warning(warning)
            tabs = st.tabs(["Resume", "Cover letter", "Email", "What was sent" if kit.get("sent_answers") else "Form answers", "Notes and job"])
            with tabs[0]:
                if kit["resume"]:
                    st.text_area("Your resume for this job", kit["resume"], height=360, key=f"resume_{number}", on_change=keep_field, args=(user, kit, "resume", f"resume_{number}"))
                else:
                    st.caption("No tailored resume for this job yet.")
            with tabs[1]:
                letter_box(user, kit, number)
            with tabs[2]:
                email_box(user, kit, number)
            with tabs[3]:
                ready = None if kit.get("sent_answers") else answers_text(user)
                if kit.get("sent_answers"):
                    st.markdown(filled_html(kit["sent_answers"]), unsafe_allow_html=True)
                elif ready:
                    st.caption("Copy these into the company's form. Check that each one is true for this job.")
                    st.code(ready, language=None, wrap_lines=True)
                else:
                    st.caption("Answer the questions on My profile, and they will be here to copy.")
            with tabs[4]:
                st.text_area("My notes", kit["notes"], placeholder="Who called, what they asked, what to do next", key=f"notes_{number}", on_change=keep_field, args=(user, kit, "notes", f"notes_{number}"))
                st.caption("The job description, saved here in case the post is taken down")
                with st.container(height=220):
                    st.text(kit["description"] or "The company gave no description.")

            if kit["resume"] or kit["letter"]:
                agreed = st.checkbox("I read everything, and it is all true about me.", value=bool(kit.get("read")), key=f"true_{number}", on_change=mark_read, args=(user, kit, f"true_{number}"))
                a, b, c = st.columns(3)
                with a:
                    if kit["resume"]:
                        st.download_button("Download resume", resume_to_docx_bytes(kit["resume"]), safe_filename(kit["company"], kit["title"]), WORD_TYPE, width="stretch", disabled=not agreed, key=f"dl_r_{number}")
                with b:
                    if kit["letter"]:
                        st.download_button("Download cover letter", letter_to_docx_bytes(kit["letter"]), safe_filename(kit["company"], kit["title"], "Cover_Letter"), WORD_TYPE, width="stretch", disabled=not agreed, key=f"dl_l_{number}")
                with c:
                    apply_button(user, kit, number, "row")
                if not agreed and can_send(kit):
                    st.caption("Tick the box above, and these buttons turn on.")
            if st.button("Remove this job", type="tertiary", key=f"remove_{number}"):
                delete_application(user, kit["url"])
                st.rerun()
