import html
import streamlit as st
from account import current_user, load_applications, save_application
from docx_export import letter_to_docx_bytes, safe_filename
from flow import FLOW_CSS, page_header, need_resume
from kit import KIT_CSS, WORD_TYPE, letter_box, new_kit, number_for, write_again
from levels import check_level_fit
from skills import match_resume_to_job
from orbit_ui import badge, hero, install, stats
from logos import logo, logo_css

user = current_user()
st.markdown(FLOW_CSS + KIT_CSS, unsafe_allow_html=True)
install()
hero("Write the letter that fits.", "Build a focused cover letter from your real experience and the requirements of each job.", "letters")
st.markdown("""
<style>
.st-key-letter_workspace { background:white; border:1px solid #e4e7f0; border-radius:22px; padding:1.3rem; animation:du-enter .4s ease both; }
.st-key-letter_workspace textarea { line-height:1.7!important; background:#fffefa!important; padding:1rem!important; }
.st-key-letter_pick { background:white; border:1px solid #e4e7f0; border-radius:22px; padding:1.1rem; }
@media(prefers-reduced-motion:reduce){.st-key-letter_workspace{animation:none;}}
</style>""", unsafe_allow_html=True)

if need_resume():
    kits = load_applications(user)
    st.markdown(logo_css({kit["company"] for kit in kits}), unsafe_allow_html=True)
    stats([("Jobs in your workspace",len(kits)),("Letters prepared",sum(bool(kit.get("letter")) for kit in kits))])
    left, right = st.container(), st.container()
    with left, st.container(key="letter_pick"):
        by_url = {kit["url"]: kit for kit in kits}
        url = None
        if kits:
            if st.session_state.get("letter_job") not in by_url:
                _ = st.session_state.pop("letter_job", None)
            url = st.selectbox("Choose a job", list(by_url), format_func=lambda u: f"{by_url[u]['company']} · {by_url[u]['title']}", key="letter_job")
            selected = by_url[url]
            if selected.get("place"):
                st.caption(selected["place"])
            with st.expander("Job description"):
                st.text(selected.get("description") or "No description saved.")
        with st.expander("Paste a new job", expanded=not kits):
            with st.form("paste_job", border=False):
                link = st.text_input("Link to the job", placeholder="https://")
                company = st.text_input("Company", max_chars=80)
                title = st.text_input("Job title", max_chars=120)
                words = st.text_area("Job description", height=160, max_chars=20000)
                sent = st.form_submit_button("Add this job", type="primary")
            if sent:
                if not link.strip().startswith("https://") or not company.strip() or not title.strip() or len(words.split()) < 20:
                    st.error("Please fill in all four boxes. The link starts with https://, and the description needs at least 20 words.")
                elif link.strip() in by_url:
                    st.error("This job is already in your list.")
                else:
                    job = {"url": link.strip(), "company": company.strip(), "title": title.strip(), "location": "", "description": words}
                    _, fit, _ = check_level_fit(job, "new_grad")
                    save_application(user, new_kit({"job": job, "match": match_resume_to_job(st.session_state["resume_text"], words), "fit": fit}))
                    _ = st.session_state.pop("letter_job", None)        # the new job is first in the list
                    st.rerun()
    with right:
        if url:
            kit, number = by_url[url], number_for(url, user)
            with st.container(key="letter_workspace"):
                status = "Draft ready" if kit.get("letter") else "Ready to write"
                words = len((kit.get("letter") or "").split())
                st.markdown(f"<div class='du-job-head'>{logo(kit['company'])}<div><b>{html.escape(kit['title'])}</b><small>{html.escape(kit['company'])} · Cover letter</small></div>{badge(status,'ready' if kit.get('letter') else '')}</div>", unsafe_allow_html=True)
                if kit.get("letter"):
                    st.caption(f"{words} words · editable draft")
                if st.button("Write a new letter" if kit["letter"] else "Write my letter", type="secondary" if kit["letter"] else "primary", icon=":material/auto_awesome:", key=f"write_{number}"):
                    with st.spinner("Gemini is writing, then our code checks it. About 20 seconds."):
                        problem = write_again(user, kit, number)
                    if problem:
                        st.error(problem)
                    else:
                        st.rerun()
                for warning in kit["warnings"]:
                    if warning.startswith("Letter"):
                        st.warning(warning)
                letter_box(user, kit, number)
                if kit["letter"]:
                    agreed = st.checkbox("I read it, and it is all true about me.", key=f"letter_true_{number}")
                    st.download_button("Download as Word", letter_to_docx_bytes(kit["letter"]), safe_filename(kit["company"], kit["title"], "Cover_Letter"), WORD_TYPE, disabled=not agreed, key=f"letter_dl_{number}")
