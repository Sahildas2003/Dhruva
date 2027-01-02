"""My profile and the Resume Builder. Two pages in the side bar that share the same saved resume."""
import html
import re
import streamlit as st
from account import current_user, person_photo, load_answers, load_profile, save_profile, delete_profile
from ats import GOAL, check_resume, fixes_for, group_scores
from docx_export import resume_to_docx_bytes
from night import picture
from question_list import BASIC, MORE, GROUPS, OPTIONAL, SKIP, is_asked, is_answered, show_answer
from resume_parts import TITLES, DATE_RANGE, join_resume, years_worked
from resume_education import education_review
from tailor import improve_part
from upload_dialog import open_upload_dialog

TABS = ["My resume", "ATS check"]
MAIN_PARTS = ["summary", "experience", "education", "skills", "projects", "certifications"]
AI_PARTS = ["summary", "experience", "education", "projects", "leadership"]
CONTACT = [("email", "Application email"), ("phone", "Phone"), ("location", "Location"), ("linkedin", "LinkedIn"), ("github", "GitHub"), ("website", "Website")]

ME_CSS = """
<style>
/* White cards on the same light page as Home and Jobs */
[class*="st-key-panel_"], .st-key-me_card { background: #FFFFFF; border: 1px solid #E2E6F0; border-radius: 18px; padding: 1.4rem 1.6rem; box-shadow: 0 12px 28px -24px rgba(30, 27, 75, 0.5); animation: panel 0.5s cubic-bezier(.2, 1, .3, 1) both; }
.st-key-me_card { position: sticky; top: 1rem; }

/* The night sky lives only here, in the banner */
.me-banner, .st-key-panel_empty { background: linear-gradient(90deg, rgba(11, 16, 48, 0.88), rgba(30, 27, 90, 0.25) 60%, rgba(11, 16, 48, 0.1)), #0B1030 center 22% / cover no-repeat; }
.me-banner { display: flex; align-items: center; gap: 1.5rem; border-radius: 22px; padding: 1.7rem 2rem; margin-bottom: 1.5rem; color: #FFFFFF; animation: panel 0.5s cubic-bezier(.2, 1, .3, 1) both; }
.me-pic { object-fit: cover; flex: none; width: 88px; height: 88px; border-radius: 50%; background: linear-gradient(135deg, #6366F1, #4338CA); border: 3px solid rgba(255, 255, 255, 0.85); color: #FFFFFF; display: flex; align-items: center; justify-content: center; font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: 1.9rem; }
.me-who { flex: 1; min-width: 0; }
.me-name { font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: clamp(1.7rem, 3vw, 2.5rem); line-height: 1.1; color: #FFFFFF; overflow-wrap: anywhere; }
.me-title { color: #E0E7FF; margin-top: 0.4rem; line-height: 1.45; font-size: 1.05rem; }
.st-key-panel_empty { padding: 2.6rem 2.2rem; } .st-key-panel_empty .ats-say { color: #FFFFFF; } .st-key-panel_empty .ats-sub { color: #E0E7FF; }

/* The score ring fills up when the page opens. Gold means the goal is reached */
@property --full { syntax: '<percentage>'; inherits: false; initial-value: 0%; }
.score { --hue: #818CF8; --rest: #E6E9F5; --hole: #FFFFFF; --ink: #0F172A; flex: none; width: 104px; aspect-ratio: 1; border-radius: 50%; display: flex; align-items: center; justify-content: center; background: conic-gradient(var(--hue) var(--full), var(--rest) 0); animation: fillup 1.3s ease-out 0.2s backwards; }
.score.good { --hue: #F2B31B; } .score.low { --hue: #F0645A; }
.me-banner .score { --rest: rgba(199, 210, 254, 0.28); --hole: #11163D; --ink: #FFFFFF; }
.score div { width: 80%; aspect-ratio: 1; border-radius: 50%; background: var(--hole); display: flex; flex-direction: column; align-items: center; justify-content: center; color: var(--ink); line-height: 1; }
.score b { font-family: 'Fraunces', Georgia, serif; font-size: 1.95rem; } .score small { font-size: 0.72rem; margin-top: 0.25rem; }
.score.big { width: 190px; } .score.big b { font-size: 3.6rem; } .score.big small { font-size: 0.9rem; color: #475569; }

/* Contact details */
.me-rows { margin-bottom: 0.7rem; }
.me-row { padding: 0.42rem 0; } .me-row span { display: block; color: #64748B; font-size: 0.85rem; } .me-row b { font-weight: 500; color: #0F172A; overflow-wrap: anywhere; } .me-row b.none { color: #4338CA; }

/* Tabs */
.st-key-me_tabs button { min-height: 2.8rem; border-radius: 999px !important; background: #FFFFFF; border: 1px solid #D5DAE8; color: #334155; padding: 0 1.25rem; margin-right: 0.35rem; }
.st-key-me_tabs button p { font-size: 1rem; font-weight: 600; } .st-key-me_tabs button:hover { border-color: #4338CA; color: #4338CA; }
.st-key-me_tabs button:is([aria-checked="true"], [aria-pressed="true"], [data-testid="stBaseButton-pillsActive"], [data-selected]) { background: #4338CA !important; border-color: #4338CA !important; color: #FFFFFF !important; }

/* Resume parts */
.part-h { font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: 1.4rem; color: #0F172A; }
.part { color: #334155; line-height: 1.65; margin-top: 0.4rem; overflow-wrap: anywhere; } .part .top { color: #0F172A; font-weight: 600; margin-top: 0.9rem; } .part .top:first-child { margin-top: 0; } .part .when { color: #4338CA; font-size: 0.92rem; } .part ul { margin: 0.3rem 0 0; padding-left: 1.15rem; } .part li { margin: 0.25rem 0; }
.tags { display: flex; flex-wrap: wrap; gap: 0.45rem; margin-top: 0.5rem; } .tags span { background: #EEF2FF; border: 1px solid #D9DFFC; border-radius: 999px; padding: 0.25rem 0.8rem; font-size: 0.9rem; color: #3730A3; }
.ba { display: grid; grid-template-columns: 1fr 1fr; gap: 0.9rem; margin: 0.6rem 0; } .ba > div { border-radius: 14px; padding: 1rem 1.1rem; background: #F5F6FA; border: 1px solid #E2E6F0; } .ba > div:last-child { background: #ECFDF5; border-color: #6EE7B7; } .ba small { color: #475569; font-weight: 600; }
[class*="st-key-ai_"] button p::before { content: '✦ '; color: #D99A06; }

/* ATS check */
.ats-say { font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: clamp(1.7rem, 2.6vw, 2.5rem); line-height: 1.1; color: #0F172A; } .ats-sub { color: #475569; line-height: 1.6; margin: 0.5rem 0 1rem; max-width: 560px; }
.gauge { display: grid; grid-template-columns: minmax(130px, 210px) 1fr 74px; align-items: center; gap: 0.9rem; padding: 0.32rem 0; color: #334155; font-size: 0.95rem; } .gauge i, .lights { display: block; height: 9px; border-radius: 9px; background: #E6E9F5; overflow: hidden; } .gauge i::before { content: ''; display: block; height: 100%; width: var(--w); border-radius: 9px; background: #4F46E5; animation: grow 1s ease-out 0.3s backwards; } .gauge span:last-child { text-align: right; color: #475569; }
.fix { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; } .fix b { font-size: 1.12rem; color: #0F172A; } .fix em { font-style: normal; font-weight: 700; color: #3730A3; background: #EEF2FF; border-radius: 999px; padding: 0.15rem 0.75rem; white-space: nowrap; font-size: 0.88rem; }
.fix-how { color: #475569; line-height: 1.6; margin: 0.35rem 0; } .fix-line { background: #F5F6FA; border-radius: 8px; padding: 0.4rem 0.8rem; margin: 0.45rem 0; color: #334155; font-size: 0.95rem; line-height: 1.5; }
.done-list { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: 0.7rem; } .done-list span { color: #065F46; background: #ECFDF5; border-radius: 999px; padding: 0.28rem 0.85rem; font-size: 0.9rem; }

/* Application answers */
.qa { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; color: #475569; line-height: 1.45; } .qa b { color: #0F172A; font-weight: 600; overflow-wrap: anywhere; } .qa b.none { color: #4338CA; font-weight: 500; }
.lights { margin: 0.6rem 0 0.2rem; } .lights i { display: block; height: 100%; border-radius: 9px; background: #4F46E5; animation: grow 1s ease-out backwards; }

@keyframes panel { from { opacity: 0; transform: translateY(16px); } }
@keyframes fillup { from { --full: 0%; } }
@keyframes grow { from { width: 0; } }
@media (max-width: 760px) { .ba, .qa { grid-template-columns: 1fr; gap: 0.3rem; } .st-key-me_card { position: static; } .me-banner { flex-wrap: wrap; padding: 1.4rem; gap: 1rem; } .me-pic { width: 70px; height: 70px; font-size: 1.5rem; } .score:not(.big) { width: 84px; margin-left: auto; } .me-who { order: 3; flex-basis: 100%; } .gauge { grid-template-columns: 1fr 74px; } .gauge i { grid-column: 1 / -1; grid-row: 2; } }
@media (max-width: 1100px) { [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-me_card) { flex-wrap: wrap; } [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-me_card) > [data-testid="stColumn"] { flex: 1 1 100% !important; min-width: 100% !important; } .st-key-me_card { position: static; } }
@media (prefers-reduced-motion: reduce) { .score, .gauge i::before, .lights i, .me-banner, .st-key-me_card, [class*="st-key-panel_"] { animation: none !important; } }
</style>
"""

safe = html.escape


def show(code):
    st.markdown(code, unsafe_allow_html=True)


def ring(score, label, big=False):
    mood = "good" if score >= GOAL else "mid" if score >= 65 else "low"
    return f"<div class='score {mood} {'big' if big else ''}' style='--full:{score}%'><div><b>{score}</b><small>{label}</small></div></div>"


def keep(user, profile):
    # Save the profile, and use the new words in the job search too
    save_profile(user, profile)
    st.session_state["resume_text"] = join_resume(profile)
    _ = st.session_state.pop("results", None)
    st.session_state["tailored"] = {}


def edit_part(part):
    st.session_state["edit_part"] = part
    st.session_state["builder_tab"] = TABS[0]
    _ = st.session_state.pop("ai_idea", None)


def ask_on_laptop(keys, selected=None):
    # Send these questions to the laptop page
    for old in ("draft", "q_problem", "q_finished", "answers_done", "q_selected"):
        _ = st.session_state.pop(old, None)
    st.session_state["q_only"], st.session_state["q_step"] = list(dict.fromkeys(keys)), 0
    if selected:
        st.session_state["q_selected"] = selected
    st.switch_page("views/questions.py")


def with_job_questions(keys):
    # After "Do you have a job?" come pay and notice. The laptop only asks them if the answer is Yes
    return [k for key in keys for k in (("has_job", "current_pay", "notice_days") if key == "has_job" else (key,))]


def part_html(key, text):
    # Bullets become a list, dates turn indigo, and the first line of each job is bold
    rows = [line for line in text.split("\n") if line.strip()]
    if key == "skills" and len(rows) >= 3 and sum("," in line for line in rows) >= 3:
        return "<div class='part'>" + "".join(f"<div>{safe(line)}</div>" for line in rows) + "</div>"        # "ML & DL  PyTorch, Keras": keep each group on its own row
    if key in ("skills", "languages") and "• " not in text:
        words = [w.strip() for w in re.split(r"[,|;\n]|(?<=\w):\s", text) if w.strip()]
        return "<div class='tags'>" + "".join(f"<span>{safe(w)}</span>" for w in words) + "</div>"
    code, in_list, last = "", False, "start"
    for line in text.split("\n"):
        if line.startswith("• "):
            code += ("" if in_list else "<ul>") + f"<li>{safe(line[2:])}</li>"
            in_list, last = True, "bullet"
            continue
        if in_list:
            code, in_list = code + "</ul>", False
        dates = DATE_RANGE.search(line)
        if dates and len(line) - len(dates[0]) < 6:
            code, last = code + f"<div class='when'>{safe(line)}</div>", "when"
        elif key in ("experience", "projects", "education", "leadership") and last in ("start", "bullet", "when" if key == "education" else "bullet"):
            code, last = code + f"<div class='top'>{safe(line)}</div>", "top"
        else:
            code, last = code + f"<div>{safe(line)}</div>", "line"
    return f"<div class='part'>{code}{'</ul>' if in_list else ''}</div>"


# ---------- Top: the night sky banner with your name and score ----------
def my_banner(profile, score):
    name = profile["name"] or "Your name"
    letters = "".join(word[0] for word in name.split()[:1] + name.split()[1:][-1:]).upper()
    photo = person_photo(current_user())
    face = f"<img class='me-pic' src='{photo}' alt='Your photo'>" if photo else f"<div class='me-pic'>{safe(letters)}</div>"
    show(f"<div class='me-banner'>{face}<div class='me-who'><div class='me-name'>{safe(name)}</div><div class='me-title'>{safe(profile['title'])}</div></div>{ring(score, 'ATS score')}</div>")


# ---------- Left: how to reach you ----------
def my_card(user, profile):
    rows = "".join(
        f"<div class='me-row'><span>{label}</span><b class='{'' if profile.get(key) else 'none'}'>{safe(profile.get(key) or 'Not found yet')}</b></div>"
        for key, label in CONTACT if profile.get(key) or key != "website"
    )
    years = years_worked(profile)
    worked = f"{years:g} years" if years else "Add dates to see it"
    show(f"<div class='me-rows'>{rows}<div class='me-row'><span>Experience from resume dates</span><b>{worked}</b></div></div>")
    st.button("Edit my details", key="me_edit", width="stretch", on_click=edit_part, args=("contact",))
    if st.button("Open Resume Builder", key="me_builder", width="stretch"):
        st.switch_page("views/resume_builder.py")
    if st.button("Account settings", key="me_account", width="stretch"):
        st.switch_page("views/sign_in.py")


def file_buttons(profile):
    with st.container(horizontal=True, key="me_files"):
        st.download_button("Download as Word", resume_to_docx_bytes(join_resume(profile)), file_name="My_Resume.docx", key="me_word",
                           help="One clean column, with normal headings, so ATS software can read it")
        if st.button("Upload another resume", key="me_upload"):
            st.session_state["after_upload"] = "profile"
            open_upload_dialog(from_profile=True)


# ---------- Tab 1: the resume ----------
def contact_form(user, profile):
    # A saved change shows up in the banner and on both pages
    with st.container(key="panel_contact"):
        show("<div class='part-h'>Your details</div>")
        with st.form("contact_form", border=False):
            new = {"name": st.text_input("Full name", profile["name"]), "title": st.text_input("Title", profile["title"], placeholder="Machine Learning Engineer")}
            columns = st.columns(2)
            for i, (key, label) in enumerate(CONTACT):
                new[key] = columns[i % 2].text_input(label, profile.get(key, ""))
            if st.form_submit_button("Save", type="primary"):
                profile.update({key: " ".join(value.split()) for key, value in new.items()})
                keep(user, profile)
                _ = st.session_state.pop("edit_part")
                st.rerun()
        if st.button("Cancel", key="contact_cancel"):
            _ = st.session_state.pop("edit_part")
            st.rerun()


def ai_idea(user, profile, key, idea):
    # Show the AI's version next to the old one. Nothing changes until the person says yes
    new, problems = idea["text"], idea["problems"]
    if new is None:
        st.error(" ".join(problems))
    else:
        show(f"<div class='ba'><div><small>Now</small>{part_html(key, profile['parts'][key])}</div><div><small>New</small>{part_html(key, new)}</div></div>")
        if problems:
            st.warning("Please check this carefully. " + " ".join(problems))
        else:
            st.caption("Our code found no new skills and no new numbers. Please still read it: only keep it if every word is true.")
        if st.button("Use the new one", type="primary", key=f"use_{key}", disabled=bool(problems)):
            profile["parts"][key] = new
            keep(user, profile)
            _ = st.session_state.pop("ai_idea")
            st.rerun()
    if st.button("Keep the old one", key=f"keep_{key}"):
        _ = st.session_state.pop("ai_idea")
        st.rerun()


def one_part(user, profile, key):
    text = profile["parts"].get(key, "")
    with st.container(key=f"panel_{key}"):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            show(f"<div class='part-h'>{TITLES[key]}</div>")
            with st.container(horizontal=True, width="content"):
                if text and key in AI_PARTS and st.button("Improve with AI", key=f"ai_{key}"):
                    with st.spinner("Rewording it, without adding anything..."):
                        new, problems = improve_part(TITLES[key], text)
                    st.session_state["ai_idea"] = {"part": key, "text": new, "problems": problems}
                    _ = st.session_state.pop("edit_part", None)
                st.button("Edit" if text else "Add", key=f"edit_{key}", on_click=edit_part, args=(key,))
        idea = st.session_state.get("ai_idea")
        if st.session_state.get("edit_part") == key:
            with st.form(f"form_{key}", border=False):
                new = st.text_area(TITLES[key], text, height=max(160, min(520, 40 + 27 * (text.count("\n") + len(text) // 90 + 2))), label_visibility="collapsed", max_chars=12000)
                st.caption("Start a line with - to make a bullet point." if key not in ("skills", "summary", "languages") else "Put commas between them." if key != "summary" else "Two or three sentences are enough.")
                saved = st.form_submit_button("Save", type="primary")
            if saved:
                clean = re.sub(r"(?m)^\s*[-–*•]\s+", "• ", new).strip()
                if clean:
                    profile["parts"][key] = clean
                else:
                    _ = profile["parts"].pop(key, None)
                keep(user, profile)
                _ = st.session_state.pop("edit_part")
                st.rerun()
            if st.button("Cancel", key=f"cancel_{key}"):
                _ = st.session_state.pop("edit_part")
                st.rerun()
        elif idea and idea["part"] == key:
            ai_idea(user, profile, key, idea)
        elif text:
            show(part_html(key, text))
        else:
            show("<div class='part'>Nothing here yet.</div>")


def resume_tab(user, profile):
    if st.session_state.get("edit_part") == "contact":
        contact_form(user, profile)
    for key in TITLES:
        if key in MAIN_PARTS or profile["parts"].get(key) or st.session_state.get("edit_part") == key:
            one_part(user, profile, key)
    missing = [key for key in TITLES if key not in MAIN_PARTS and not profile["parts"].get(key) and st.session_state.get("edit_part") != key]
    if missing:
        with st.container(key="panel_more"):
            show("<div class='part-h'>Add these if you have them</div>")
            with st.container(horizontal=True):
                for key in missing:
                    st.button(TITLES[key], key=f"add_{key}", on_click=edit_part, args=(key,))
            if st.button("Delete my resume from Dhruva", key="drop_resume"):
                delete_profile(user)
                for old in ("resume_text", "file_name", "file_id", "results", "tailored", "edit_part", "ai_idea"):
                    _ = st.session_state.pop(old, None)
                st.rerun()


# ---------- Tab 2: the ATS check ----------
def ats_tab(score, checks):
    fixes = fixes_for(checks)
    with st.container(key="panel_score"):
        left, right = st.columns([0.6, 1.4], vertical_alignment="center", gap="large")
        with left:
            show(ring(score, "out of 100", big=True))
        with right:
            if score >= GOAL:
                say, sub = "Your resume is ATS friendly", "Software can read it well. Any fix below makes it even stronger."
            else:
                say, sub = f"{GOAL - score} points to go", f"Aim for {GOAL} or more. Start with the first fix below, because it gives you the most points."
            show(f"<div class='ats-say'>{say}</div><div class='ats-sub'>{sub}</div>" + "".join(
                f"<div class='gauge'><span>{group}</span><i style='--w:{got / most * 100:.0f}%'></i><span>{got:g} of {most}</span></div>" for group, got, most in group_scores(checks)))
        st.caption("ATS is the software companies use to read resumes. Every company's software is different, so this score is Dhruva's own estimate, not a promise.")
    for i, fix in enumerate(fixes):
        with st.container(key=f"panel_fix{i}"):
            lines = "".join(f"<div class='fix-line'>{safe(line)}</div>" for line in fix["lines"])
            show(f"<div class='fix'><b>{fix['title']}</b><em>+{fix['gain']:g} points</em></div><div class='fix-how'>{safe(fix['fix'])}</div>{lines}")
            if fix["go"] != "download":
                st.button("Fix it now", key=f"fix_{i}", on_click=edit_part, args=(fix["go"],))
    good = [c["title"] for c in checks if c["most"] - c["got"] < 0.3]
    if good:
        with st.container(key="panel_good"):
            show("<div class='part-h'>Already good</div><div class='done-list'>" + "".join(f"<span>✓ {title}</span>" for title in good) + "</div>")


# ---------- Tab 3: the application answers ----------
def answers_tab(user):
    answers = load_answers(user)
    in_order = sorted([q for q in BASIC + MORE if q["kind"] != "optional"], key=lambda q: GROUPS.index(q["group"]))        # the same order as on this page
    asked = [q for q in in_order if is_asked(q, answers)]
    empty = [q["key"] for q in asked if not is_answered(q, answers)]
    done = len(asked) - len(empty)
    with st.container(key="panel_answers"):
        title = "Every answer is ready" if not empty else f"{done} of {len(asked)} answered"
        show(f"<div class='ats-say'>{title}</div><div class='lights'><i style='width:{done / len(asked) * 100:.0f}%'></i></div><div class='ats-sub'>These are the questions job forms ask again and again. Dhruva can use these answers on employer forms. Review them before sending.</div>")
        words = "Answer them all in one go" if not done else f"Answer the other {len(empty)}" if len(empty) > 1 else "Answer the last one"
        if empty and st.button(words, type="primary", key="answers_more"):
            ask_on_laptop(with_job_questions(empty))
    for number, group in enumerate(GROUPS):
        with st.container(key=f"panel_group{number}"):
            show(f"<div class='part-h'>{group}</div>")
            for q in [q for q in asked if q["group"] == group]:
                ready = is_answered(q, answers)
                line, change = st.columns([4, 2], vertical_alignment="center")
                with line:
                    show(f"<div class='qa'><span>{q['short']}</span><b class='{'' if ready else 'none'}'>{safe(show_answer(q, answers)) if ready else 'Not answered yet'}</b></div>")
                with change:
                    if st.button("Change" if ready else "Add", key=f"qa_{q['key']}", width="stretch"):
                        # Start with the selected answer, then continue through all
                        # unfinished answers instead of returning after one edit.
                        remaining = [key for key in empty if key != q["key"]]
                        ask_on_laptop(with_job_questions([q["key"], *remaining]), selected=q["key"])
    with st.container(key="panel_optional"):
        show("<div class='part-h'>About you, optional</div><div class='fix-how'>\"Prefer not to say\" is always fine. Dhruva never uses these to score or rank jobs.</div>")
        show("".join(f"<div class='qa' style='padding:.35rem 0'><span>{label}</span><b>{safe(answers.get(key, SKIP))}</b></div>" for key, (label, _) in OPTIONAL.items()))
        if st.button("Change", key="qa_optional"):
            ask_on_laptop(["optional"])


# ---------- The two pages ----------
def show_page(builder):
    # builder=True is the Resume Builder, builder=False is My profile
    user = current_user()
    show(ME_CSS)
    show(f"<style>.me-banner, .st-key-panel_empty {{ background-image: linear-gradient(90deg, rgba(11, 16, 48, 0.88), rgba(30, 27, 90, 0.25) 60%, rgba(11, 16, 48, 0.1)), url(data:image/jpeg;base64,{picture()}); }}</style>")
    profile = load_profile(user)

    if profile is None:
        # No resume yet: one clear thing to do
        with st.container(key="panel_empty"):
            show("<div class='ats-say'>Let's build your profile</div><div class='ats-sub'>Upload your resume. Dhruva fills in your profile, checks how ATS friendly it is, and shows you what to fix.</div>")
            if st.button("Upload my resume", type="primary", key="empty_upload"):
                st.session_state["after_upload"] = "profile"
                open_upload_dialog(from_profile=True)
        if not builder and load_answers(user):
            answers_tab(user)
        return

    education_review(user, profile)
    score, checks = check_resume(profile, profile.get("facts"))
    my_banner(profile, score)
    if builder:
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            with st.container(key="me_tabs", width="content"):
                st.session_state.setdefault("builder_tab", TABS[0])
                tab = st.pills("Part of the builder", TABS, key="builder_tab", label_visibility="collapsed", required=True)
            with st.container(width="content"):
                file_buttons(profile)
        if tab == TABS[1]:
            ats_tab(score, checks)
        else:
            resume_tab(user, profile)
        return

    left, right = st.columns([1, 2.6], gap="medium")
    with left, st.container(key="me_card"):
        my_card(user, profile)
    with right:
        if st.session_state.get("edit_part") == "contact":
            contact_form(user, profile)
        with st.expander("Resume optimizer", expanded=True):
            st.caption("Compare suggestions with your current resume before saving. Dhruva can tighten your summary and turn existing project details into clearer bullets.")
            for part in AI_PARTS:
                if part in MAIN_PARTS and profile["parts"].get(part):
                    one_part(user, profile, part)
        answers_tab(user)
