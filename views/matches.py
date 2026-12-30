import html
import streamlit as st
from account import current_user, load_applications
from form_answers import posting_key
from find import ago
from flow import flow_bar, page_header, need_resume

FIT_STARS = {"good": "★★★", "stretch": "★★☆", "not a fit": "★☆☆"}
FIT_WORD = {"good": "Great fit", "stretch": "Stretch, worth a try", "not a fit": "Not yet"}
FIT_COLOR = {"good": "#059669", "stretch": "#B45309", "not a fit": "#DC6B4A"}
FIT_BG = {"good": "#ECFDF5", "stretch": "#FFFBEB", "not a fit": "#FEF2F2"}

FILTERS = {"All": None, "Great fits": "good", "Stretch": "stretch", "Not yet": "not a fit"}

MOST_TOGETHER = 30       # jobs in one batch

MATCH_CSS = """
<style>
.job-top { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; }
.job-company { font-size: 0.8rem; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; color: #4338CA; }
.fit-tag { font-size: 0.78rem; font-weight: 700; padding: 0.25rem 0.65rem; border-radius: 999px; white-space: nowrap; }
.job-title { font-family: 'Fraunces', Georgia, serif; font-size: 1.35rem; font-weight: 700; color: #0F172A; line-height: 1.25; margin: 0.5rem 0 0.2rem; }
.job-loc { color: #64748B; font-size: 0.9rem; margin-bottom: 0.8rem; }
.meter { height: 8px; background: #ECEAE4; border-radius: 999px; overflow: hidden; }
.meter-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #4338CA, #06B6D4); }
.meter-label { font-size: 0.82rem; color: #475569; margin: 0.35rem 0 0.7rem; }
.chip { display: inline-block; font-size: 0.78rem; padding: 0.2rem 0.6rem; border-radius: 999px; margin: 0 0.3rem 0.35rem 0; border: 1px solid; }
.chip-have { background: #ECFDF5; color: #047857; border-color: #A7F3D0; }
.chip-miss { background: #FFFBEB; color: #B45309; border-color: #FDE68A; }
.why { font-size: 0.85rem; color: #64748B; margin: 0.3rem 0 0.6rem; }
.tally { display: flex; gap: 0.8rem; flex-wrap: wrap; margin: 0.4rem 0 1.2rem; }
.tally div { background: white; border: 1px solid #E7E5E0; border-radius: 14px; padding: 0.6rem 1rem; font-size: 0.92rem; color: #334155; }
.st-key-batch_bar { position: fixed; bottom: 1.2rem; left: calc(100vw - var(--page) / 2); transform: translateX(-50%); width: min(620px, 92vw); z-index: 50; background: #FFFFFF; border: 1px solid #A5B4FC; border-radius: 16px; padding: 0.8rem 1.2rem; box-shadow: 0 16px 34px -18px rgba(30, 27, 75, 0.5); }
.tally b { font-size: 1.25rem; margin-right: 0.3rem; }
</style>
"""


def skill_lists(match):
    # These names must match what match_resume_to_job returns in skills.py
    have = match["found_in_resume"]
    missing = match["missing_from_resume"]
    return have, missing


def chips(skills, kind, limit):
    shown = "".join(f"<span class='chip chip-{kind}'>{html.escape(s)}</span>" for s in skills[:limit])
    if len(skills) > limit:
        shown += f"<span class='chip chip-{kind}'>+{len(skills) - limit} more</span>"
    return shown


def job_card_html(job, fit, match):
    pct = match["match_percent"]
    low = " · rough estimate (short job description)" if match.get("confidence") == "low" else ""
    return (
        f"<div class='job-top'>"
        f"<div class='job-company'>{html.escape(job['company'])}</div>"
        f"<div class='fit-tag' style='color:{FIT_COLOR[fit]}; background:{FIT_BG[fit]}'>{FIT_STARS[fit]} {FIT_WORD[fit]}</div>"
        f"</div>"
        f"<div class='job-title'>{html.escape(job['title'])}</div>"
        f"<div class='job-loc'>{html.escape(job.get('location') or 'Location not listed')} · <b>{ago(job)}</b></div>"
        f"<div class='meter'><div class='meter-fill' style='width:{pct}%'></div></div>"
        f"<div class='meter-label'><b>{pct}%</b> of this job's skills are on your resume{low}</div>"
    )


def pick(result):
    # Tick or untick a job for "apply together"
    picked = st.session_state["picked"]
    url = result["job"]["url"]
    if url in picked:
        del picked[url]
    else:
        picked[url] = result


# ---------- The page ----------
flow_bar(3)

if need_resume():
    st.markdown(MATCH_CSS, unsafe_allow_html=True)
    results = st.session_state.get("results")
    excluded = {posting_key(kit) for kit in load_applications(current_user()) if kit["status"] != "Saved"}
    if results is not None:
        results = [result for result in results if posting_key(result["job"]) not in excluded]
    picked = st.session_state.get("picked", {})
    for url, result in list(picked.items()):
        if posting_key(result["job"]) in excluded:
            del picked[url]

    if results is None:
        page_header("Step 4 · Matches", "No search yet", "Tell us what to look for, and your star map appears here.")
        if st.button("Choose what to search →", type="primary"):
            st.switch_page("views/search.py")

    elif len(results) == 0:
        page_header("Step 4 · Matches", "The sky is quiet tonight", "We didn't find jobs for that search.")
        st.info("💡 Try more roles, add 'Remote', or leave the places empty to search everywhere.")
        if st.button("← Change my search", type="primary"):
            st.switch_page("views/search.py")

    else:
        counts = {fit: sum(1 for r in results if r["fit"] == fit) for fit in FIT_STARS}
        page_header("Step 4 · Matches", "Your star map", f"{len(results)} real jobs, each with an honest fit for you.")

        st.markdown(
            "<div class='tally'>"
            f"<div><b style='color:{FIT_COLOR['good']}'>{counts['good']}</b>great fits</div>"
            f"<div><b style='color:{FIT_COLOR['stretch']}'>{counts['stretch']}</b>stretch</div>"
            f"<div><b style='color:{FIT_COLOR['not a fit']}'>{counts['not a fit']}</b>not yet</div>"
            "</div>",
            unsafe_allow_html=True,
        )

        choice = st.pills(
            "Show",
            list(FILTERS.keys()),
            selection_mode="single",
            default="All",
            key="match_filter",
            label_visibility="collapsed",
        )
        wanted = FILTERS.get(choice)
        shown = [r for r in results if wanted is None or r["fit"] == wanted]

        if "show_n" not in st.session_state:
            st.session_state["show_n"] = 10
        visible = shown[: st.session_state["show_n"]]

        # ---------- The card grid: two cards per row ----------
        for start in range(0, len(visible), 2):
            row = st.columns(2)
            for col, r in zip(row, visible[start:start + 2]):
                job, match, fit = r["job"], r["match"], r["fit"]
                have, missing = skill_lists(match)
                with col:
                    with st.container(border=True):
                        st.markdown(job_card_html(job, fit, match), unsafe_allow_html=True)
                        if have:
                            st.markdown(chips(have, "have", 5), unsafe_allow_html=True)
                        if missing:
                            st.markdown(chips(missing, "miss", 4), unsafe_allow_html=True)
                        st.markdown(f"<div class='why'>💬 {html.escape(r['reason'])}</div>", unsafe_allow_html=True)

                        picked = st.session_state.setdefault("picked", {})
                        full = len(picked) >= MOST_TOGETHER and job["url"] not in picked
                        st.checkbox("Add to my batch", value=job["url"] in picked, key=f"pick_{job['url']}", disabled=full, on_change=pick, args=(r,))
                        a, b, c = st.columns([1, 1.2, 1.3])
                        with a:
                            st.link_button("Job post ↗", job["url"], width="stretch")
                        with b:
                            if st.button("Tailor resume", key=f"tailor_{job['url']}", width="stretch"):
                                st.session_state["chosen"] = r
                                st.switch_page("views/tailor_page.py")
                        with c:
                            if st.button("Apply for me", key=f"quick_{job['url']}", type="primary", width="stretch", help="Uses your own resume from your profile, and fills in the company's form"):
                                st.session_state["quick"] = [r]
                                st.switch_page("views/apply.py")

        chosen = st.session_state.get("picked", {})
        if chosen:
            with st.container(key="batch_bar", horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
                st.markdown(f"**{len(chosen)} of {MOST_TOGETHER} jobs picked**", width="content")
                if st.button(f"Apply to {len(chosen)}", type="primary", key="batch_go"):
                    st.session_state["quick"] = list(chosen.values())
                    chosen.clear()
                    st.switch_page("views/apply.py")

        # ---------- Show more, problems, honesty note, back ----------
        if len(shown) > len(visible):
            if st.button(f"Show more ({len(shown) - len(visible)} left)", width="stretch"):
                st.session_state["show_n"] += 10
                st.rerun()

        problems = st.session_state.get("problems") or []
        if problems:
            with st.expander(f"⚠️ {len(problems)} job boards didn't answer this time"):
                for p in problems:
                    st.caption(str(p))

        st.caption("⭐ Ranked by fit for your level first, then by how many of the job's skills your resume shows. "
                   "A score is a guide, not a promise: always read the job yourself.")

        if st.button("← Change my search"):
            st.switch_page("views/search.py")