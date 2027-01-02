import html
import hashlib
import re
import time
import streamlit as st
import find
import sender
from job_search import US_STATES
from account import current_user, load_answers, load_applications, save_answers, save_application
from flow import need_resume
from form_answers import form_link, no_ai_rule, posting_key, same_as, simple, length_problem, text_size
from kit import KIT_CSS, can_send, filled_html, find_salary, harvest, manual_application_links, mark_applied, new_kit, nice_date, number_for, repair_box, show_kit, today
from logos import logo, logo_css
from night import picture
from orbit_ui import art, fresh_badge, install
import application_ui

TABS = ["Search jobs", "Applications"]
PAGE = 24            # cards on the first screen
MOST = 30            # jobs in one go
NO_FILTERS = {"words": "", "country": "United States", "types": [], "regions": [], "places": [], "levels": [], "date": "Past month", "companies": [], "sites": [], "years": None, "without": ""}

AUTO_CSS = """
<style>
.st-key-aa_top { overflow:hidden; position:relative; isolation:isolate; border-radius: 24px; padding: 1.8rem 2rem 1.4rem; margin-bottom: 0.6rem; background: #0B1030 center 25% / cover no-repeat; }
.st-key-aa_top::before { content:""; position:absolute; z-index:-1; right:6%; top:2%; width:190px; height:190px; border-radius:50%; background:radial-gradient(circle,#c7d2fe35 0%,transparent 68%); animation:du-glow 5s ease-in-out infinite alternate; pointer-events:none; }
.aa-h { font-family: 'Fraunces', Georgia, serif; font-size: clamp(2rem, 3.4vw, 2.9rem); font-weight: 700; color: #FFFFFF; line-height: 1.1; } .aa-p { color: #E0E7FF; font-size: 1.05rem; margin: 0.35rem 0 0.6rem; }
.st-key-aa_tabs button { border-radius: 999px !important; background: rgba(255, 255, 255, 0.14); border: 1px solid rgba(255, 255, 255, 0.35); color: #FFFFFF; min-height: 2.6rem; padding: 0 1.2rem; margin-right: 0.3rem; }
.st-key-aa_tabs button p { font-weight: 600; } .st-key-aa_tabs button:is([aria-checked="true"], [aria-pressed="true"], [data-selected], [data-testid="stBaseButton-pillsActive"]) { background: #FFFFFF !important; color: #3730A3 !important; }

/* Filters */
.st-key-aa_filters button { border-radius: 999px; background: #FFFFFF; } .st-key-aa_filters [class*="st-key-f_on_"] button { background: #EEF2FF; border-color: #A5B4FC; color: #3730A3; }
.aa-count { color: #475569; } .aa-count b { color: #0F172A; }

/* Job cards: as many next to each other as fit */
.st-key-aa_grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(275px, 1fr)); gap: 1rem; }
.st-key-aa_quick { background: #EEF2FF; border-radius: 14px; padding: 0.5rem 1rem; } .st-key-aa_quick button { border-radius: 999px; background: #FFFFFF; min-width: 3.2rem; }
[class*="st-key-jc_"] { background: #FFFFFF; border: 1px solid #E2E6F0; border-radius: 20px; padding: 0.55rem; transition: transform 0.2s, box-shadow 0.2s; }
[class*="st-key-jc_"]:hover { transform: translateY(-3px); box-shadow: 0 18px 34px -20px rgba(30, 27, 75, 0.45); }
[class*="st-key-jc_"]:has(input[type="checkbox"]:checked) { border-color: #4F46E5; box-shadow: 0 0 0 2px rgba(79, 70, 229, 0.25); }
.jc { border-radius: 14px; padding: 1rem; min-height: 238px; display: flex; flex-direction: column; } .jc a, .jc a:hover { color: #0F172A; text-decoration: none; }
.jc-fresh { outline:2px solid #34d399; outline-offset:-2px; }
[class*="st-key-jc_"]:has(.jc-fresh) { border-color:#6ee7b7; box-shadow:0 7px 22px -11px #10b98188; animation:du-card-arrive .75s cubic-bezier(.17,.89,.45,1.15) both; }
@media(prefers-reduced-motion:reduce){[class*="st-key-jc_"]:has(.jc-fresh){animation:none;}}
.jc0 { background: #EEF2FF; } .jc1 { background: #E0F2FE; } .jc2 { background: #ECFDF5; } .jc3 { background: #FEF7E0; } .jc4 { background: #F5F0FF; } .jc5 { background: #FFF1EC; }
.jc-top { display: flex; align-items: center; gap: 0.6rem; } .jc-top .lg { width: 38px; height: 38px; } .jc-co { min-width: 0; flex: 1; line-height: 1.3; } .jc-co b { display: block; color: #0F172A; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .jc-co small { display: block; color: #64748B; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.jc-match { background: #FFFFFF; border-radius: 999px; padding: 0.2rem 0.65rem; font-size: 0.82rem; font-weight: 700; color: #334155; white-space: nowrap; } .jc-match.hi { background: #D1FAE5; color: #065F46; }
.jc-title { font-weight: 700; font-size: 1.12rem; line-height: 1.32; margin: 0.8rem 0 0.4rem; overflow-wrap: anywhere; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.jc-where { color: #475569; font-size: 0.9rem; line-height: 1.5; } .jc-when { color: #3730A3; font-weight: 600; }
.jc-chips { margin-top: auto; padding-top: 0.8rem; display: flex; flex-wrap: wrap; gap: 0.35rem; } .jc-chips span { background: rgba(255, 255, 255, 0.85); border-radius: 999px; padding: 0.18rem 0.6rem; font-size: 0.8rem; color: #334155; } .jc-chips span.have { color: #047857; font-weight: 600; } .jc-chips span.yrs { color: #3730A3; font-weight: 700; }
.jc-pay { font-size: 0.88rem; color: #64748B; padding: 0.2rem 0.4rem; } .jc-pay b { color: #0F172A; }
.st-key-aa_bar { position: fixed; bottom: 1.2rem; left: calc(100vw - var(--page) / 2); transform: translateX(-50%); width: min(640px, 92vw); z-index: 50; background: #FFFFFF; border: 1px solid #A5B4FC; border-radius: 999px; padding: 0.6rem 0.8rem 0.6rem 1.5rem; box-shadow: 0 16px 34px -14px rgba(30, 27, 75, 0.55); }

/* Applications */
[class*="st-key-ap_"] [data-testid="stMarkdownContainer"] { margin-bottom: 0; }
.ap { animation:du-enter .28s ease both; display: flex; align-items: center; gap: 0.9rem; } .ap .lg { width: 44px; height: 44px; } .ap-co { flex: 1; min-width: 0; line-height: 1.4; } .ap-co b { color: #0F172A; } .ap-co small { display: block; color: #475569; font-size: 0.93rem; overflow-wrap: anywhere; }
.ap-steps { display: flex; gap: 5px; width: 190px; } .ap-steps i { flex: 1; font-style: normal; font-size: 0.74rem; color: #64748B; border-top: 5px solid #E6E9F5; padding-top: 0.25rem; } .ap-steps i.on { border-color: #059669; color: #065F46; } .ap-steps i.now { border-color: #818CF8; animation: aa-pulse 1.1s ease-in-out infinite alternate; } .ap-steps i.bad { border-color: #F0645A; }
.ap-state { width: 170px; font-weight: 600; color: #334155; font-size: 0.92rem; } .ap-state small { display: block; font-weight: 400; color: #64748B; }
.ap-yes { background: #F5F6FF; border-left: 4px solid #818CF8; border-radius: 0 12px 12px 0; padding: 0.7rem 1rem; margin-bottom: 0.5rem; color: #334155; } .ap-yes b { color: #0F172A; }
@keyframes aa-pulse { to { border-color: #C7D2FE; } }
@media (max-width: 900px) { .ap { flex-wrap: wrap; } .ap-steps, .ap-state { width: 100%; } }
@media (prefers-reduced-motion: reduce) { .ap-steps i.now,.ap,.st-key-aa_top::before { animation: none; } }
</style>
"""

user = current_user()
box = st.session_state
problems = box.setdefault("apply_problems", [])
hidden = box.setdefault("aa_hidden", set())
chosen = box.setdefault("aa_chosen", {})
esc = html.escape


# ---------- Sending ----------
def already(result):
    key = posting_key(result["job"])
    matches = [kit for kit in load_applications(user) if posting_key(kit) == key]
    return next((kit for kit in matches if kit["status"] not in ("Saved", "Ready")), matches[0] if matches else None)


def apply_now(results):
    # One press for one job or many. The helper does the rest in the background: resume, form, answers, sending
    ready = []
    for result in results:
        job = result["job"]
        old = already(result)
        if old and (old["status"] not in ("Saved", "Ready") or old.get("serial_waiting") or sender.progress(number_for(old["url"], user))):
            problems.append(f"{old['company']}: you already applied to this job.")
            continue
        kit = new_kit(result)
        kit["own"] = (old or {}).get("own", {})
        if not sender.form_of(kit):
            problems.append(f"{kit['company']}: Dhruva can't fill in this company's form. Please use the job post.")
            continue
        kit.update(resume=box["resume_text"], read=True)
        if not sender.why_not():
            ready.append(kit)
        else:
            save_application(user, kit)
    if ready:
        from scheduler import queue_manual
        problems.extend(queue_manual(user, ready))
    chosen.clear()
    box["later"] = False
    box["apply_go"] = "Applications"


def permission_words():
    st.markdown("When I press Apply, Dhruva may do all of this for me, without showing it first:")
    st.markdown("- write a resume and cover letter for each job, only from facts in my resume\n- fill in the form and answer the questions\n- send it")
    st.caption("You can read everything that was sent in My Files. Dhruva pauses for missing facts, employer agreements, and verification. It also asks for codes from your email and for robot checks. Companies that forbid AI help are left out.")


def agree_box(saved):
    # Off until the person ticks it
    return st.checkbox("Also tick the plain company boxes for me: \"I read the privacy notice\" and \"my information is true\".", value=bool(saved.get("agree_for_me")), key="agree_box",
                       help="Without this, Dhruva stops and shows you every form that has such a box. Contracts, AI rules, and permission for messages or recordings are always shown to you.")


def press_apply(results):
    apply_now(results)
    st.rerun()


@st.dialog("Application settings")
def settings():
    saved = load_answers(user)
    st.caption("Dhruva prepares a tailored resume and cover letter for every job.")
    ways = {True: "Fill in and send everything for me", False: "Show me each form before it is sent"}
    auto = st.radio("After I press Apply", list(ways), format_func=ways.get, index=0 if sender.is_auto(user) else 1)
    sure = True
    if auto and not saved.get("send_without_review"):
        permission_words()
        sure = st.checkbox("Yes. My resume and my saved answers are true, and Dhruva may do this for me.", key="auto_yes_2")
    agree = auto and agree_box(saved)
    if st.button("Save", type="primary", key="settings_save", disabled=not sure):
        save_answers(user, {**saved, "send_without_review": auto, "agree_for_me": bool(auto and agree)})
        st.rerun()


@st.dialog("Add your own link")
def own_link():
    link = st.text_input("Link to the job", placeholder="https://job-boards.greenhouse.io/...")
    st.caption("Works with jobs on Greenhouse, Lever and Ashby.")
    if st.button("Apply for me", type="primary", key="link_go"):
        with st.spinner("Reading the job"):
            job, wrong = find.job_from_link(link)
        if wrong:
            st.error(wrong)
        else:
            match, fit, reason = find.judge(box["resume_text"], level(), job["url"], job["title"], job["description"])
            result = {"job": job, "match": match, "fit": fit, "reason": reason}
            apply_now([result])
            st.rerun()


def level():
    # How experienced the person is: from the search page, or from their answers
    if box.get("level"):
        return box["level"] if box["level"] in ("student", "new_grad", "junior", "mid", "senior") else "new_grad"
    years = load_answers(user).get("years") or 0
    return "new_grad" if years < 1 else "junior" if years < 3 else "mid" if years < 5 else "senior"


# ---------- Tab 1: search ----------
def choose(result):
    url = result["job"]["url"]
    if url in chosen:
        del chosen[url]
    else:
        chosen[url] = result


def keep(result):
    kit = new_kit(result)
    kit.update(status="Saved", dates={"Saved": kit["dates"]["Ready"]})
    save_application(user, kit)


def reset_page():
    box["aa_shown"] = PAGE


def a_filter(name, label, options, column):
    # One round button that opens a small list. It turns purple when it's in use
    on = bool(filters[name])
    with column.container(key=f"f_on_{name}" if on else None, width="content"):
        with st.popover(f"{label} · {len(filters[name])}" if on else label):
            filters[name] = st.pills(label, options, selection_mode="multi", default=filters[name], key=f"aa_{name}", on_change=reset_page) if len(options) < 8 else st.multiselect(label, options, default=filters[name], key=f"aa_{name}", on_change=reset_page)


def card_html(result):
    job, match = result["job"], result["match"]
    skills, more = find.top_skills(match, job["description"])
    years = find.years_text(job["description"])
    have = set(match["found_in_resume"])
    chips = (f"<span class='yrs'>{years}</span>" if years else "") + "".join(f"<span class='{'have' if s in have else ''}'>{esc(s)}</span>" for s in skills) + (f"<span>+{more}</span>" if more else "")
    percent = match["match_percent"]
    fresh = find.is_fresh(job)
    return (
        f"<div class='jc jc{sum(map(ord, job['company'])) % 6}{' jc-fresh' if fresh else ''}'><div class='jc-top'>{logo(job['company'])}<div class='jc-co'><b>{esc(job['company'])}</b><small>{esc(find.host(job))}</small></div>"
        f"<span class='jc-match {'hi' if percent >= 60 and result['fit'] != 'not a fit' else ''}'>{percent}% match</span></div>"
        f"<div class='jc-title'><a href='{esc(job['url'], quote=True)}' target='_blank' rel='noopener noreferrer'>{esc(job['title'])}</a></div>"
        f"<div class='jc-where'>{esc(job['location'] or 'Place not listed')}<br><span class='jc-when'>{find.ago(job)}</span>{' ' + fresh_badge() if fresh else ''}</div><div class='jc-chips'>{chips}</div></div>"
    )


def show_fresh_jobs():
    filters["date"] = "Past 2 days"
    box["aa_date"] = "Past 2 days"
    reset_page()


def search_tab():
    watch()
    with st.container(horizontal=True, vertical_alignment="bottom"):
        filters["words"] = st.text_input("Search", filters["words"], placeholder="Search jobs by title, skill or company", label_visibility="collapsed", key="aa_words", on_change=reset_page, width="stretch")
        filters["country"] = st.selectbox("Country", list(find.COUNTRIES), index=list(find.COUNTRIES).index(filters["country"]), label_visibility="collapsed", key="aa_country", on_change=reset_page, width=190)

    with st.spinner("Asking every company for its open jobs. The first time can take up to a minute."):
        everything = find.every_job()
    if not everything:
        st.warning("We couldn't reach the job boards. Please check your internet and refresh the page.")
        return

    row = st.container(horizontal=True, key="aa_filters")
    if row.button("Application settings", icon=":material/settings:", key="aa_settings"):
        settings()
    if row.button("Add your own link", icon=":material/add_link:", key="aa_link"):
        own_link()
    row.button("Fresh · 48h", icon=":material/bolt:", key="aa_fresh", on_click=show_fresh_jobs)
    with row.container(key="f_on_date" if filters["date"] != "Any time" else None, width="content"):
        with st.popover(filters["date"]):
            filters["date"] = st.radio("Date posted", list(find.DATES), index=list(find.DATES).index(filters["date"]), key="aa_date", on_change=reset_page)
    with row.popover("U.S. locations"):
        states = st.multiselect("States", list(US_STATES), key="aa_states", on_change=reset_page)
        cities = st.text_input("Cities", placeholder="Philadelphia, Jersey City", key="aa_cities", on_change=reset_page)
        filters["regions"] = states + [city.strip() for city in cities.split(",") if city.strip()]
    a_filter("types", "Job type", find.KINDS, row)
    a_filter("places", "Workplace", find.WORKPLACES, row)
    a_filter("levels", "Level", find.LEVELS, row)
    with row.container(key="f_on_years" if filters["years"] is not None else None, width="content"):
        with st.popover("Years" if filters["years"] is None else f"Up to {filters['years']} years"):
            choices = {"Any": None, "Up to 1 year": 1, "Up to 2 years": 2, "Up to 3 years": 3, "Up to 5 years": 5}
            filters["years"] = choices[st.radio("Years the job asks for", list(choices), index=list(choices.values()).index(filters["years"]), key="aa_years", on_change=reset_page)]
    a_filter("companies", "Company", sorted({job["company"] for job in everything}), row)
    a_filter("sites", "Job site", list(find.SITES), row)
    with row.container(key="f_on_without" if filters["without"] else None, width="content"):
        with st.popover("Exclude"):
            filters["without"] = st.text_input("Words you don't want in the title or company", filters["without"], placeholder="sales, clearance", key="aa_without", on_change=reset_page)
    if filters != NO_FILTERS and row.button("Clear all", type="tertiary", key="aa_clear"):
        for key in [key for key in box if key.startswith("aa_") and key.removeprefix("aa_") in NO_FILTERS]:
            del box[key]
        for key in ("aa_states", "aa_cities"):
            _ = box.pop(key, None)
        box["filters"] = dict(NO_FILTERS)
        st.rerun()

    applications = load_applications(user)
    saved_postings = {posting_key(kit) for kit in applications if kit["status"] == "Saved"}
    excluded = {posting_key(kit) for kit in applications if kit["status"] != "Saved"}
    for url, result in list(chosen.items()):
        if posting_key(result["job"]) in excluded:
            del chosen[url]
    found = find.pick(filters, box["resume_text"], hidden, excluded)
    shown = box.setdefault("aa_shown", PAGE)
    with st.spinner("Reading the best ones and comparing them with your resume"):
        results = find.judged(found[:shown * 2], box["resume_text"], level(), filters)
    if not results:
        st.info("No open jobs match that. Try fewer words, another date, or fewer filters.")
        return
    fresh_count = sum(find.is_fresh(r["job"]) for r in results[:shown])
    st.markdown(f"<div class='aa-count'>Showing <b>{min(shown, len(results)):,}</b> ranked jobs. Best fit first."
                + (f" &nbsp; <span class='fresh-badge'>{fresh_count} fresh in the last 48h</span>" if fresh_count else "")
                + "</div>", unsafe_allow_html=True)

    with st.container(horizontal=True, vertical_alignment="center", key="aa_quick"):
        st.markdown("Pick the best", width="content")
        for many in (10, 15, 20, 25, 30):
            if st.button(str(many), key=f"aa_pick_{many}"):
                box["aa_pick"], box["aa_shown"] = many, max(shown, many + 10)
                st.rerun()
    if "aa_pick" in box:
        # The best jobs whose form Dhruva can fill in
        chosen.clear()
        wanted, fits = box.pop("aa_pick"), [r for r in results if form_link(r["job"])]
        chosen.update({r["job"]["url"]: r for r in fits[:wanted]})
        if len(fits) < wanted:
            st.info(f"Dhruva can fill in {len(fits)} of these jobs. Search again with fewer filters to get more.")
    cards = results[:shown]
    st.markdown(logo_css({r["job"]["company"] for r in cards}), unsafe_allow_html=True)
    with st.container(key="aa_grid"):
        for result in cards:
            url, number = result["job"]["url"], number_for(result["job"]["url"], user)
            with st.container(key=f"jc_{number}"):
                st.markdown(card_html(result), unsafe_allow_html=True)
                pay = find_salary(result["job"]["description"])
                st.markdown(f"<div class='jc-pay'>{'<b>' + esc(pay) + '</b>' if pay else 'Salary not listed'}</div>", unsafe_allow_html=True)
                with st.container(horizontal=True, vertical_alignment="center"):
                    st.checkbox("Select", value=url in chosen, key=f"sel_{number}_{url in chosen}", disabled=len(chosen) >= MOST and url not in chosen, on_change=choose, args=(result,), width="stretch")
                    if st.button("", icon=":material/close:", key=f"hide_{number}", help="Hide this job"):
                        hidden.add(url)
                        _ = chosen.pop(url, None)
                        st.rerun()
                    saved = posting_key(result["job"]) in saved_postings
                    if st.button("", icon=":material/bookmark_added:" if saved else ":material/bookmark:", key=f"save_{number}", help="Saved" if saved else "Save for later", disabled=saved):
                        keep(result)
                        st.rerun()
                    if problem == "public":
                        st.link_button("Apply", url, type="primary")
                    elif st.button("Apply", type="primary", key=f"apply_{number}"):
                        press_apply([result])
    if len(found) > shown:
        _, middle, _ = st.columns([1, 1, 1])
        if middle.button("Show more jobs", width="stretch", key="aa_more"):
            box["aa_shown"] = shown + PAGE
            st.rerun()

    if chosen:
        with st.container(key="aa_bar", horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            st.markdown(f"**{len(chosen)} selected**" + (f" (the most is {MOST})" if len(chosen) >= MOST else ""), width="content")
            with st.container(horizontal=True, width="content"):
                if st.button("Clear", type="tertiary", key="aa_none"):
                    chosen.clear()
                    st.rerun()
                if problem != "public" and st.button(f"Apply to {len(chosen)}", type="primary", key="aa_all"):
                    press_apply(list(chosen.values()))


# ---------- Tab 2: applications ----------
def group_of(kit, now):
    if kit.get("serial_waiting") and kit["status"] == "Ready":
        return "On the way"
    if kit["status"] not in ("Ready", "Saved"):
        return "Sent"
    if now is None:
        return "Needs you"        # a special resume that waits to be read
    return "Needs you" if now["state"] in sender.NEEDS_YOU else "Did not go" if now["state"] in ("failed", "skip") else "On the way"


def row_html(kit, now):
    # Started, filled in, sent: like the steps of a parcel
    state = "queued" if kit.get("serial_waiting") and kit["status"] == "Ready" else now["state"] if now else "sent" if group_of(kit, now) == "Sent" else "read"
    marks = {"sent": ("on", "on", "on"), "waiting": ("now", "", ""), "filling": ("on", "now", ""), "failed": ("on", "bad", ""), "read": ("", "", ""), "ask": ("on", "now", ""), "check": ("on", "on", "now"), "code": ("on", "on", "now"), "robot": ("on", "on", "now"), "window": ("on", "on", "now"), "unsure": ("on", "on", "bad"), "skip": ("on", "bad", ""), "queued": ("", "", ""), "document": ("on", "now", ""), "policy_clear": ("on", "now", "")}.get(state, ("on", "bad", ""))
    words = "Waiting in line" if state == "queued" else "Read it first" if state == "read" else kit["status"] if state == "sent" and kit["status"] != "Applied" else sender.SAYS.get(state, "Please check")
    day = kit["dates"].get("Applied")
    return application_ui.application_card(kit, logo(kit["company"]), state, marks, words, f"Sent · {nice_date(day)}" if day else "")


def fit_answer(key, q, value):
    limit, words = q.get("max_chars"), q.get("max_words")
    if not (length_problem(value, limit, words) and q["kind"] in ("text", "long")):
        return value
    if key in box:
        return value
    from tailor import fit_complete_sentences
    # Opening a question dialog should never make a blocking AI call.
    return fit_complete_sentences(value, limit, words) or value


def one_box(key, q, value=None):
    # One question of the company, with the right kind of box
    label = q["label"].replace("[", "(").replace("]", ")")
    if q["kind"] == "tick":
        answer = "Yes" if st.checkbox(label, value=bool(value), key=key) else None
    elif q["kind"] == "choice" or q.get("options"):
        options = q["options"]
        if q.get("many"):
            answer = st.multiselect(label, options, default=[v for v in options if v in (value or "")] or None, key=key)
        else:
            answer = st.selectbox(label, options, index=options.index(value) if value in options else None, placeholder="Choose one", key=key)
    elif q["kind"] == "file":
        answer = st.file_uploader(label, type=["pdf", "docx", "txt", "png", "jpg", "jpeg"], key=key)
    else:
        value = fit_answer(key, q, value)
        answer = (st.text_area(label, value or "", key=key, height=150) if q["kind"] == "long" else st.text_input(label, value or "", key=key)).strip()
        chars, words = text_size(answer)
        sizes = []
        if q.get("max_chars"):
            sizes.append(f"{chars} / {q['max_chars']} characters")
        if q.get("max_words"):
            sizes.append(f"{words} / {q['max_words']} words")
        if sizes:
            st.caption(" · ".join(sizes))
    if q.get("help") and simple(q["help"]) not in simple(q["label"]):
        st.caption(esc(q["help"]))
    for link in q.get("links") or []:
        st.link_button("Open the document", link, icon=":material/description:", type="tertiary")
    return answer


def review(kit, number, now):
    """The filled-in form. Gemini's answers can be changed, promises are read, and one press sends it."""
    drafts = [line for line in now["filled"] if line["from"] == "draft"]
    promises = [line for line in now["filled"] if line["from"] == "agree"]
    saved = [line for line in now["filled"] if line["from"] == "saved"]
    if drafts:
        st.markdown("**Written by Gemini from your resume. Read each one, and change what isn't right.**")
    new = {}
    for i, line in enumerate(drafts):
        new[line["label"]] = one_box(f"rev_{number}_{i}", line, line["value"])
        if line.get("warning"):
            st.warning(f"Check this one. {line['warning']}")
    if promises:
        st.markdown("**The company asks you to agree to this**")
        for i, line in enumerate(promises):
            st.markdown(f"<div class='ap-yes'>{esc(line['label'])}{'<br><small>' + esc(line['help']) + '</small>' if line.get('help') else ''}<br>Your answer: <b>{esc(line['value'])}</b></div>", unsafe_allow_html=True)
            for k, link in enumerate(line.get("links") or []):
                st.link_button("Open the document", link, icon=":material/description:", type="tertiary", key=f"doc_{number}_{i}_{k}")
    with st.expander(f"{len(saved)} filled answers from your profile and documents", expanded=True):
        st.markdown(filled_html(saved), unsafe_allow_html=True)
    photo = sender.picture(number)
    if photo:
        with st.expander("See the form"):
            st.image(photo)
    fine = st.checkbox("I read everything. It is true, and I agree." if promises else "I read everything, and it is true.", key=f"fine_{number}")
    valid_lengths = all(not length_problem(new[line["label"]], line.get("max_chars"), line.get("max_words")) for line in drafts)
    if not valid_lengths:
        st.warning("One of the edited answers exceeds the employer’s limit.")
    if st.button("Send it", type="primary", key=f"yes_{number}", disabled=not fine or not valid_lengths):
        changed = {line["label"]: new[line["label"]] for line in drafts if (", ".join(new[line["label"]]) if isinstance(new[line["label"]], list) else new[line["label"]]) != line["value"]}
        if not all(new.values()):
            st.error("One answer is empty. The company needs them all.")
        else:
            sender.remember_own(user, kit, changed, [])
            if sender.tell_helper(number, "send", changes=changed) is False:
                st.error("The application has changed. Refresh its status and try again.")
                return
            not_now()
            st.rerun()


def stop_job(kit, number):
    not_now()
    kit.update(status="Saved", serial_waiting=False)
    kit["dates"].setdefault("Saved", kit["dates"].get("Ready"))
    save_application(user, kit)
    sender.stop(number)
    st.rerun()


def act(kit, number, now):
    # What the person can do for one job that is not finished
    state = now["state"]
    if state in ("ask", "code"):
        ready = state == "ask" and bool(now.get("questions")) and all(simple(q["label"]) in kit.get("own", {}) for q in now["questions"])
        if st.button("Type the code" if state == "code" else "Review saved answers" if ready else "Confirm", type="primary", key=f"pop_{number}"):
            box["later"] = False
            box["recovery_job"] = number
            st.rerun()
        return
    if state in ("document", "failed", "unsure", "robot", "skip", "window", "policy_clear"):
        words = now.get("words", "")
        if "Something went wrong with this form" in words:
            words = "The background application stopped. Your saved answers are ready to recover."
        st.markdown(f"<div class='kit-line'>{esc(words)}</div>", unsafe_allow_html=True)
        action = "View employer rule" if state == "skip" and now.get("questions") else "Resolve in Dhruva"
        if st.button(action, type="primary", key=f"recover_{number}"):
            box["later"] = False
            box["recovery_job"] = number
            st.rerun()
        if state == "unsure":
            st.caption("Check whether the employer already received your application before applying manually.")
        manual_application_links(kit, "card", user)
        return
    if state == "check":
        if st.button("Review and send", type="primary", key=f"review_open_{number}"):
            box["recovery_job"] = number
            st.rerun()
    if st.button("Stop this job", key=f"stop_{number}", type="tertiary"):
        stop_job(kit, number)


def by_hand(kit, number, now):
    # The person says it is sent. Dhruva has no proof of its own, and remembers that
    kit["by_hand"] = True
    mark_applied(user, kit, now.get("filled"))
    sender.stop(number)
    st.rerun()


def all_now():
    kits = [kit for kit in load_applications(user) if kit["status"] != "Saved" or sender.progress(number_for(kit["url"], user))]
    return [(kit, number_for(kit["url"], user), sender.progress(number_for(kit["url"], user)) if kit["status"] in ("Ready", "Saved") else None) for kit in kits]


def call_worker():
    # A lost wake-up call must never leave jobs waiting forever. Ask again when nothing has moved for a while
    if not sender.hosted():
        return
    states = [now["state"] for _, _, now in all_now() if now]
    if "waiting" not in states or any(state in ("filling", "code") for state in states):
        box["called"] = time.time()
    elif time.time() - box.setdefault("called", time.time()) > 75:
        box["called"] = time.time()
        sender.wake_worker()


@st.fragment(run_every=2)
def watch():
    # Looks every 2 seconds, and draws the whole page again only when something changed
    if box.get("pop") or box.get("recovery_job"):
        return
    kits = load_applications(user)
    sent = harvest(user, kits)
    call_worker()
    marks = {number: ("queued" if kit.get("serial_waiting") and kit["status"] == "Ready" else (now or {}).get("state")) for kit, number, now in all_now()}
    if sent or marks != box.get("aa_marks"):
        box["aa_marks"] = marks
        st.rerun()


def applications_tab():
    everything = all_now()
    if not everything:
        with st.container(border=True):
            st.markdown("**Nothing here yet.** Press Apply on a job, and you can follow it here.")
        return
    watch()
    if ask_me():
        return
    repair_box(user)
    groups = {"All": len(everything), "Needs you": 0, "On the way": 0, "Sent": 0, "Did not go": 0}
    for kit, _, now in everything:
        groups[group_of(kit, now)] += 1
    st.markdown(application_ui.CSS, unsafe_allow_html=True)
    application_ui.overview(groups)
    application_ui.activity_heading(groups)
    with st.container(key="aa_history_filters"):
        show = st.pills("Show", list(groups), format_func=lambda name: f"{name} {groups[name]}", default="All", label_visibility="collapsed", key="aa_group") or "All"
    st.markdown(logo_css({kit["company"] for kit, _, _ in everything}), unsafe_allow_html=True)

    order = {"Needs you": 0, "On the way": 1, "Did not go": 2, "Sent": 3}
    for kit, number, now in sorted(everything, key=lambda row: order[group_of(row[0], row[2])]):
        group = group_of(kit, now)
        if show not in ("All", group):
            continue
        with st.container(border=True, key=f"ap_{number}"):
            st.markdown(row_html(kit, now), unsafe_allow_html=True)
            if kit.get("serial_waiting") and kit["status"] == "Ready":
                if st.button("Remove from queue", key=f"queue_stop_{number}", type="tertiary"):
                    stop_job(kit, number)
            elif now:
                if now["state"] not in ("waiting", "filling"):
                    act(kit, number, now)
            elif group == "Sent":
                pass        # the tracker shows where it stands, My Files shows what was sent
            elif can_send(kit):
                show_kit(user, kit, number, opened=True)


# ---------- The small window: one question, Dhruva's answer, Confirm ----------
def waiting_questions():
    # One dialog per application. Every outstanding answer is submitted together.
    codes, asked, recoveries = [], [], []
    for kit, number, now in all_now():
        if not now:
            if kit["status"] == "Ready" and kit.get("serial_job") and not kit.get("serial_waiting"):
                recoveries.append({"recovery": {"state": "failed", "words": "This application is ready to resume.", "docs": {}}, "jobs": [(kit, number)]})
            continue
        state = now["state"]
        if state == "check":
            recoveries.append({"review": now, "jobs": [(kit, number)]})
        elif state == "code":
            codes.append({"code": True, "jobs": [(kit, number)]})
        elif state == "ask":
            questions = now.get("questions") or []
            if questions:
                asked.append({"questions": questions, "jobs": [(kit, number)]})
            else:
                recoveries.append({"recovery": now, "jobs": [(kit, number)]})
        elif state in ("document", "failed", "unsure", "robot", "skip", "window", "policy_clear"):
            recoveries.append({"recovery": now, "jobs": [(kit, number)]})
    return codes + asked + recoveries


def not_now():
    box["later"], box["pop"] = True, False
    _ = box.pop("recovery_job", None)


def ask_me():
    # Only open the application the user clicked. Never switch dialogs on a background update.
    target = box.get("recovery_job")
    if not target:
        box["pop"] = False
        return False
    waiting = waiting_questions()
    item = next((item for item in waiting if item["jobs"][0][1] == target), None)
    box["pop"] = bool(item)
    if item:
        confirm_one(item, 1)
        return True
    not_now()
    return False


def firms_html(jobs):
    kit = jobs[0][0]
    more = len({k["company"] for k, _ in jobs}) - 1
    return f"<div class='ap'>{logo(kit['company'])}<div class='ap-co'><b>{esc(kit['company'])}{f' and {more} more' if more else ''}</b><small>{esc(kit['title'])}</small></div></div>"


def confirm_one(one, left):
    # A confirmed employer restriction is informational; other problems can be resolved here.
    recovery = one.get("recovery")
    if one.get("review"):
        title = "Review this application"
    elif recovery and recovery["state"] == "skip" and recovery.get("questions"):
        title = "Application paused by employer rule"
    else:
        title = "Review application questions" if one.get("questions") else "Resolve an application in Dhruva" if recovery else "Employer verification code"
    # Keep the focused application in the page, independent of modal dismissal and fragment refreshes.
    with st.container(key="aa_question_panel", border=True):
        st.subheader(title)
        if st.button("Back to applications", icon=":material/arrow_back:", key="focus_back"):
            not_now()
            st.rerun()
        show_prompt(one, left)


def recover_application(kit, number, now):
    from tailor import check_honesty, plain_letter
    state = now["state"]
    documents = dict(now.get("docs") or {})
    details = now.get("words", "")
    legacy_document = state == "failed" and "Something went wrong with this form" in details and documents.get("resume") and not documents.get("letter")
    if state == "document" or legacy_document:
        issue = (now.get("questions") or [{}])[0]
        part = issue.get("part", "letter")
        label = "Resume" if part == "resume" else "Cover letter"
        draft = issue.get("draft") or (plain_letter(box["resume_text"], kit, sender.facts_for(user, kit).get("name", "")) if part == "letter" else box["resume_text"])
        st.warning(details if not legacy_document else "Your tailored resume is ready. Dhruva still needs a checked cover letter to continue.")
        st.caption("Edit or approve this document here. Your saved answers will be reused.")
        text = st.text_area(label, draft, height=290, key=f"recover_doc_{number}_{part}")
        facts = box["resume_text"]
        if part == "letter":
            facts += f"\n{kit['title']} {kit['company']}"
        warnings, _ = check_honesty(facts, text)
        if part == "letter":
            warnings = [warning for warning in warnings if not warning.startswith("Removed the word")]
        for warning in warnings:
            st.warning(warning)
        approved = st.checkbox("I have read this document and confirm every statement is true.", key=f"recover_doc_ok_{number}")
        if st.button("Use this document and continue", type="primary", disabled=not approved or not text.strip(), key=f"recover_doc_go_{number}"):
            documents[part] = text.strip()
            if sender.apply_for(user, kit, number, documents=documents) is False:
                st.error("This application is no longer ready to continue. Refresh its status.")
                return
            not_now()
            st.rerun()
        if st.button("Regenerate with AI", key=f"recover_regen_{number}"):
            _ = documents.pop(part, None)
            if sender.apply_for(user, kit, number, documents=documents) is False:
                st.error("This application is no longer ready to continue. Refresh its status.")
                return
            not_now()
            st.rerun()
    elif state in ("skip", "policy_clear"):
        st.warning(details if now.get("questions") or state == "policy_clear" else
                   "This application was paused by an earlier rule check. Recheck the current employer form to see the actual requirement.")
        for rule in now.get("questions") or []:
            st.markdown(f"**{esc(rule['label'])}**")
            if rule.get("help"):
                st.caption(rule["help"])
            for link in rule.get("links", []):
                st.link_button("Read employer policy", link)
        if state == "policy_clear":
            st.caption("Dhruva will check the rules again before completing the form.")
            approved = st.checkbox("I reviewed the employer’s rules and they allow me to use Dhruva.", key=f"policy_ok_{number}")
            if st.button("Continue application", type="primary", disabled=not approved, key=f"policy_continue_{number}"):
                if sender.apply_for(user, kit, number, documents=documents) is False:
                    st.error("This application is no longer ready to continue. Refresh its status.")
                    return
                not_now()
                st.rerun()
        elif any(no_ai_rule(rule) for rule in now.get("questions", [])):
            st.info("The employer requires you to complete the application personally. You can open the company’s form below and apply yourself.")
        else:
            st.caption("Rechecking reads the form only. It does not submit your application.")
            if st.button("Recheck employer rules", type="primary", key=f"policy_recheck_{number}"):
                if sender.recheck_policy(user, kit, number):
                    not_now()
                    st.rerun()
                else:
                    st.error("Dhruva could not locate this employer's application form.")
    elif state == "robot":
        st.warning("The employer requires a human verification challenge. The application is paused.")
    else:
        message = details if "Something went wrong" not in details else "The background application stopped. Dhruva has saved your answers."
        st.warning(message)
        photo = sender.picture(number)
        if photo:
            with st.expander("View the form"):
                st.image(photo)
        if state == "unsure":
            st.caption("Check for an employer confirmation before retrying to avoid a duplicate application.")
            ready = st.checkbox("I checked and did not receive a confirmation.", key=f"recover_retry_ok_{number}")
        else:
            ready = True
            st.caption("Your saved answers and checked documents will be reused.")
        if st.button("Continue in background", type="primary", disabled=not ready, key=f"recover_again_{number}"):
            if sender.apply_for(user, kit, number, documents=documents) is False:
                st.error("This application is no longer ready to continue. Refresh its status.")
                return
            not_now()
            st.rerun()
    st.markdown("**Apply yourself**")
    manual_application_links(kit, "recovery", user)
    if st.button("Close for now", key=f"recover_later_{number}", type="tertiary"):
        not_now()
        st.rerun()
    if st.button("Stop this application", key=f"recover_stop_{number}", type="tertiary"):
        box["pop"] = False
        stop_job(kit, number)


def review_questions(kit, number, questions):
    from tailor import NOT_FOR_AI
    if any(q.get("self") for q in questions):
        for q in questions:
            if q.get("self"):
                st.markdown(f"**{esc(q['label'])}**")
        st.warning("The employer requires you to complete this personally. Dhruva paused the application.")
        manual_application_links(kit, "personal", user)
        if st.button("Stop this job", key=f"personal_stop_{number}"):
            stop_job(kit, number)
        return

    if sender.hosted() and any(q.get("kind") == "file" for q in questions):
        st.info("This application requires an additional attachment. Complete that attachment on the employer website.")
        manual_application_links(kit, "cloud_attachment", user)
        if st.button("Stop this application", key=f"cloud_file_stop_{number}"):
            stop_job(kit, number)
        return
    signature = hashlib.sha256("|".join(q["label"] for q in questions).encode()).hexdigest()[:12]
    step_key = f"question_step_{number}_{signature}"
    index = min(box.get(step_key, 0), len(questions) - 1)
    st.caption(f"Question {index + 1} of {len(questions)} · {kit['company']}")
    st.progress((index + 1) / len(questions))
    values, uploads = {}, {}
    valid = True
    own = kit.get("own", {})
    for index, q in [(index, questions[index])]:
        label = q["label"]
        value = own.get(simple(label))
        if value is None:
            value = box.get(f"batch_answer_v2_{number}_{index}")
        sensitive = bool(re.search(NOT_FOR_AI, " ".join([label, *q.get("options", [])]), re.I))
        suggestion = q.get("suggest") if not sensitive and not q.get("legal") and q["kind"] not in ("file", "tick") else None
        suggestion_key = f"ai_suggestion_{number}_{signature}_{index}"
        if suggestion_key in box:
            suggestion = box[suggestion_key]
        display = dict(q)
        # Stable field type even when a later AI suggestion is longer than the initial draft.
        if display["kind"] == "text" and not display.get("options"):
            display["kind"] = "long"
        with st.container(border=True):
            if sensitive and value is None:
                st.caption("Please select your own answer for this question.")
            answer_key = f"batch_answer_v3_{number}_{signature}_{index}"
            answer = one_box(answer_key, display, value)
            if not sensitive and not q.get("legal") and q["kind"] not in ("file", "tick"):
                st.markdown("**AI suggested answer**")
                if suggestion:
                    suggestion = fit_answer(suggestion_key + "_fit", display, suggestion)
                    st.code(", ".join(suggestion) if isinstance(suggestion, list) else str(suggestion), language=None, wrap_lines=True)
                    if not length_problem(suggestion, q.get("max_chars"), q.get("max_words")):
                        use_value = suggestion
                        if q.get("many") and not isinstance(use_value, list):
                            use_value = [v for v in q.get("options", []) if v == use_value]
                        st.button("Use this suggestion", key=f"use_suggest_{number}_{index}",
                                  on_click=lambda key=answer_key, val=use_value: box.__setitem__(key, val))
                    else:
                        if st.button("Shorten suggestion", key=f"short_suggest_{number}_{index}"):
                            from tailor import shorten_form_answer
                            with st.spinner("Making the answer fit the employer’s limit…"):
                                shorter, error = shorten_form_answer(suggestion, q.get("max_chars"), user, label,
                                                                     q.get("max_words"), q.get("help", ""), interactive=True)
                            if not error:
                                box[suggestion_key] = shorter
                                st.rerun()
                            else:
                                st.info(error)
                    st.caption("Check that the suggestion is true for you before saving.")
                elif st.button("Ask Gemini for a suggestion", key=f"generate_suggest_{number}_{index}"):
                    from tailor import answer_form
                    with st.spinner("Reading the question and your profile…"):
                        drafts, error = answer_form([q], sender.facts_for(user, kit),
                            {"title": kit["title"], "company": kit["company"], "place": kit["place"], "description": kit["description"]}, user, interactive=True)
                    if drafts.get(0):
                        draft, warning, _ = drafts[0]
                        box[suggestion_key] = draft
                        if warning:
                            box[suggestion_key + "_warning"] = warning
                        st.rerun()
                    else:
                        st.info(error or "Gemini needs more facts to suggest a reliable answer. Add your own details above.")
                if box.get(suggestion_key + "_warning"):
                    st.warning(box[suggestion_key + "_warning"])
            limit = q.get("max_chars")
            size_error = length_problem(answer, limit, q.get("max_words"))
            if size_error:
                st.warning(size_error)
                valid = False
            if not answer and not (q["kind"] == "file" and value):
                valid = False
            if q.get("warning") and not ((limit or q.get("max_words")) and not size_error and ("characters" in q["warning"] or "words" in q["warning"])):
                st.caption(q["warning"])
            if q["kind"] == "file":
                if answer:
                    uploads[label] = answer
                elif value:
                    values[label] = value
            else:
                values[label] = answer
    if index > 0:
        if st.button("Previous question", key=f"previous_{number}_{signature}_{index}"):
            box[step_key] = index - 1
            st.rerun()
    final = index == len(questions) - 1
    if st.button("Finish and continue application" if final else "Save answer and next question",
                 type="primary", width="stretch", disabled=not valid, key=f"submit_questions_{number}_{signature}_{index}"):
        for label, upload in uploads.items():
            path = sender.save_answer_file(number, label, upload)
            if not path:
                return
            values[label] = path
        sender.remember_own(user, kit, values, [questions[index]["label"]] if sender.for_everyone(questions[index], kit["company"]) else [])
        if not final:
            box[step_key] = index + 1
            st.rerun()
        given = {q["label"]: kit["own"].get(simple(q["label"])) for q in questions}
        incomplete = next((i for i, q in enumerate(questions) if not given[q["label"]] or
                           length_problem(given[q["label"]], q.get("max_chars"), q.get("max_words"))), None)
        if incomplete is not None:
            box[step_key] = incomplete
            st.rerun()
        if sender.answer_for_job(user, kit, number, given) is False:
            st.error("Your answers are saved. Refresh the application status before continuing.")
            return
        _ = box.pop(step_key, None)
        not_now()
        others = sender.share_answers(user)
        st.toast("Answers saved. Dhruva is continuing this application" + (f" and {others} more that asked the same." if others else "."))
        st.rerun()
    if st.button("Close for now", key=f"questions_later_{number}", type="tertiary"):
        not_now()
        st.rerun()
    if st.button("Stop this application", key=f"questions_stop_{number}", type="tertiary"):
        stop_job(kit, number)


def show_prompt(one, left):
    jobs = one["jobs"]
    kit, number = jobs[0]
    st.markdown(firms_html(jobs), unsafe_allow_html=True)
    if one.get("review"):
        review(kit, number, one["review"])
        return
    if one.get("questions"):
        review_questions(kit, number, one["questions"])
        return
    if one.get("recovery"):
        recover_application(kit, number, one["recovery"])
        return
    if one.get("code"):
        with st.form(f"code_{number}", border=False):
            code = st.text_input("The company sent a code to your email. Type it here", max_chars=12, key=f"code_in_{number}").strip()
            if st.form_submit_button("Verify application", type="primary") and code:
                if sender.tell_helper(number, "code", code=code) is False:
                    st.error("The verification request has changed. Refresh the application status.")
                    return
                not_now()
                st.rerun()
        return


# ---------- The page ----------
install()
st.markdown(KIT_CSS + AUTO_CSS + f"<style>.st-key-aa_top {{ background-image: linear-gradient(90deg, rgba(11, 16, 48, 0.85), rgba(30, 27, 90, 0.3) 70%), url(data:image/jpeg;base64,{art('apply')}); }}</style>", unsafe_allow_html=True)
if need_resume():
    quick = box.pop("quick", None)
    if quick:
        apply_now(quick)
    if "apply_go" in box:
        box["aa_tab"] = box.pop("apply_go")
    filters = box.setdefault("filters", dict(NO_FILTERS))
    problem = sender.why_not()

    with st.container(key="aa_top"):
        st.markdown("<div class='aa-h'>Auto Apply</div><div class='aa-p'>Pick your jobs and press Apply. Dhruva prepares a resume and cover letter for each one. If a job needs your answer, it waits for you while the others go on.</div>", unsafe_allow_html=True)
        with st.container(key="aa_tabs"):
            box.setdefault("aa_tab", TABS[0])
            tab = st.pills("Part of Auto Apply", TABS, key="aa_tab", label_visibility="collapsed", required=True)
    sender.setup_box()
    for words in problems:
        st.warning(words)
    problems.clear()

    if tab == TABS[1]:
        applications_tab()
    else:
        search_tab()
