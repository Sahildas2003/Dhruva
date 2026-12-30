import html
import streamlit as st
from flow import flow_bar, page_header, need_resume
from account import current_user, load_applications, save_application
from kit import new_kit, start_apply
from tailor import tailor_resume
from docx_export import resume_to_docx_bytes, safe_filename

WORD_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
FIT_WORD = {"good": "★★★ Great fit", "stretch": "★★☆ Stretch", "not a fit": "★☆☆ Not yet"}
FIT_COLOR = {"good": "#059669", "stretch": "#B45309", "not a fit": "#DC6B4A"}

TAILOR_CSS = """
<style>
.side-company { font-size: 0.8rem; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; color: #4338CA; }
.side-title { font-family: 'Fraunces', Georgia, serif; font-size: 1.4rem; font-weight: 700; color: #0F172A; line-height: 1.25; margin: 0.4rem 0; }
.side-fit { font-weight: 700; font-size: 0.9rem; margin-bottom: 0.6rem; }
.meter { height: 8px; background: #ECEAE4; border-radius: 999px; overflow: hidden; }
.meter-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #4338CA, #06B6D4); }
.meter-label { font-size: 0.82rem; color: #475569; margin: 0.35rem 0 0.8rem; }
.chip { display: inline-block; font-size: 0.78rem; padding: 0.2rem 0.6rem; border-radius: 999px; margin: 0 0.3rem 0.35rem 0; border: 1px solid; }
.chip-have { background: #ECFDF5; color: #047857; border-color: #A7F3D0; }
.chip-miss { background: #FFFBEB; color: #B45309; border-color: #FDE68A; }
.mini-label { font-size: 0.78rem; font-weight: 700; color: #64748B; margin: 0.6rem 0 0.3rem; text-transform: uppercase; letter-spacing: 0.08em; }
.promise { background: #EEF2FF; border: 1px solid #C7D2FE; border-radius: 14px; padding: 0.8rem 1rem; color: #312E81; font-size: 0.92rem; margin: 0.8rem 0 0.4rem; }
</style>
"""


def skill_lists(match):
    have = match["found_in_resume"]
    missing = match["missing_from_resume"]
    return have, missing


def chips(skills, kind):
    return "".join(f"<span class='chip chip-{kind}'>{html.escape(s)}</span>" for s in skills)


# ---------- The page ----------
flow_bar(4)

if need_resume():
    st.markdown(TAILOR_CSS, unsafe_allow_html=True)
    chosen = st.session_state.get("chosen")

    if chosen is None:
        page_header("Step 5 · Tailor", "Pick a job first", "Choose a job on your star map, then tailor your resume for it.")
        if st.button("← Go to my matches", type="primary"):
            st.switch_page("views/matches.py")

    else:
        job, match, fit = chosen["job"], chosen["match"], chosen["fit"]
        url = job["url"]
        have, missing = skill_lists(match)

        page_header(
            "Step 5 · Tailor",
            f"Tailor for {html.escape(job['company'])}",
            html.escape(job["title"]),
        )

        left, right = st.columns([1, 1.4], gap="large")

        # ---------- Left: the job you chose ----------
        with left:
            with st.container(border=True):
                st.markdown(
                    f"<div class='side-company'>{html.escape(job['company'])}</div>"
                    f"<div class='side-title'>{html.escape(job['title'])}</div>"
                    f"<div class='side-fit' style='color:{FIT_COLOR[fit]}'>{FIT_WORD[fit]}</div>"
                    f"<div class='meter'><div class='meter-fill' style='width:{match['match_percent']}%'></div></div>"
                    f"<div class='meter-label'><b>{match['match_percent']}%</b> of this job's skills are on your resume</div>",
                    unsafe_allow_html=True,
                )
                if have:
                    st.markdown("<div class='mini-label'>✅ You have</div>" + chips(have, "have"), unsafe_allow_html=True)
                if missing:
                    st.markdown("<div class='mini-label'>📚 Not on your resume</div>" + chips(missing, "miss"), unsafe_allow_html=True)
                st.caption(f"💬 {chosen['reason']}")
                st.link_button("Open the job posting ↗", url, width="stretch")

        # ---------- Right: the tailoring studio ----------
        with right:
            with st.container(border=True):
                st.markdown("#### ✨ Make your resume fit this job")
                st.write(
                    "Gemini rewrites the **wording** of your resume so the skills you really have "
                    "stand out for this job. It must not add skills, jobs, or numbers you don't have, "
                    "and we check its work and warn you."
                )
                st.caption("🔒 Your email and phone number are hidden before your resume is sent to Google's Gemini AI.")

                if "tailored" not in st.session_state:
                    st.session_state["tailored"] = {}
                done = st.session_state["tailored"].get(url)

                if done is None:
                    if st.button("✨ Tailor my resume for this job", type="primary", width="stretch"):
                        with st.spinner("✍️ Gemini is tailoring your resume... (about 10-30 seconds)"):
                            try:
                                done = tailor_resume(st.session_state["resume_text"], job, match)
                                if done[0] is None:
                                    # Gemini failed: show why, and save nothing, so the button stays for another try
                                    st.error(" ".join(done[1]))
                                else:
                                    st.session_state["tailored"][url] = done
                                    st.rerun()
                            except Exception as error:
                                st.error(f"Sorry, tailoring didn't work this time: {error}")
                else:
                    tailored, warnings, notes = done

                    for w in warnings:
                        st.warning(w)
                    for n in notes:
                        st.info(n)

                    st.markdown("<div class='mini-label'>📄 Preview</div>", unsafe_allow_html=True)
                    with st.container(height=420, border=True):
                        st.text(tailored)

                    st.markdown(
                        "<div class='promise'>✋ <b>Before you download:</b> read every line. "
                        "You're the one sending this to a real company.</div>",
                        unsafe_allow_html=True,
                    )
                    agreed = st.checkbox(
                        "I read it, and everything in it is true about me.",
                        key=f"review_{url}",
                    )
                    st.download_button(
                        "⬇️ Download as Word (.docx)",
                        data=resume_to_docx_bytes(tailored),
                        file_name=safe_filename(job["company"], job["title"]),
                        mime=WORD_TYPE,
                        width="stretch",
                        disabled=not agreed,
                    )

                    # The tailored resume becomes an application: with a letter, or straight to the company's form
                    one, two = st.columns(2)
                    with one:
                        letter_too = st.button("Add a cover letter", width="stretch", disabled=not agreed)
                    with two:
                        apply_now = st.button("Apply for me", type="primary", width="stretch", disabled=not agreed)
                    if letter_too or apply_now:
                        user = current_user()
                        old = next((kit for kit in load_applications(user) if kit["url"] == url), None)
                        kit = old or new_kit(chosen)
                        kit.update(resume=tailored, read=True, warnings=[f"Resume: {w}" for w in warnings + notes])
                        save_application(user, kit)
                        if letter_too:
                            st.session_state["letter_job"] = url
                            st.switch_page("views/letters.py")
                        if kit["status"] == "Ready":
                            start_apply(user, [kit])
                        else:
                            st.info("You already applied to this job.")

                    if st.button("🔄 Tailor again", width="stretch"):
                        del st.session_state["tailored"][url]
                        st.rerun()

        if st.button("← Back to my matches"):
            st.switch_page("views/matches.py")