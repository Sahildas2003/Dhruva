import html
import streamlit as st
from account import current_user, load_applications, save_application
from flow import FLOW_CSS, page_header, need_resume
from kit import KIT_CSS, email_box, number_for
from skills import match_resume_to_job
from tailor import write_letter
from orbit_ui import badge, hero, install, stats
from logos import logo, logo_css

def prepare_draft(user, kit):
    resume = st.session_state["resume_text"]
    match = match_resume_to_job(resume, kit["description"])
    _, draft, problems = write_letter(resume, kit, match, user)
    if not draft or problems:
        return " ".join(problems) or "Dhruva could not prepare this draft."
    kit["email"] = draft
    save_application(user, kit)
    return None


user = current_user()
st.markdown(FLOW_CSS + KIT_CSS, unsafe_allow_html=True)
install()
hero("Start a conversation.", "Prepare personal outreach for each application. Review your draft, add a verified recruiter address, and open it in your mail app.", "recruiters")
st.markdown("""
<style>
[class*="st-key-rec_card_"] { background:#fff; border:1px solid #e4e7f0; border-radius:22px; padding:1rem 1.2rem; animation:du-enter .35s ease both; transition:border-color .2s,box-shadow .2s; }
[class*="st-key-rec_card_"]:hover { border-color:#a5b4fc; box-shadow:0 12px 26px -20px #4338ca; }
.rec-tags { display:flex;gap:.45rem;flex-wrap:wrap;margin:.5rem 0; }
@media(prefers-reduced-motion:reduce){[class*="st-key-rec_card_"]{animation:none;transition:none;}}
</style>""", unsafe_allow_html=True)

if need_resume():
    kits = load_applications(user)
    if not kits:
        st.info("Add a job first, with Auto Apply or Cover Letter. Then its email is written here.")
    st.markdown(logo_css({kit["company"] for kit in kits}), unsafe_allow_html=True)
    stats([("Drafts ready", sum(bool(k.get("email")) for k in kits)), ("Recruiter addresses", sum(bool(k.get("recruiter")) for k in kits)), ("Need a draft", sum(not k.get("email") for k in kits))])
    missing = [kit for kit in kits if not kit.get("email")]
    if missing and st.button(f"Prepare {min(len(missing), 30)} recruiter drafts", type="primary"):
        meter = st.progress(0)
        batch = missing[:30]
        for index, kit in enumerate(batch, 1):
            problem = prepare_draft(user, kit)
            if problem:
                st.error(f"{kit['company']} · {kit['title']}. {problem}")
            meter.progress(index / len(batch))
        kits = load_applications(user)

    left, right = st.columns([2, 1])
    with left:
        query = st.text_input("Find outreach", placeholder="Search by company or role", key="rec_find").strip().casefold()
    with right:
        view = st.selectbox("Show", ["All jobs", "Draft ready", "Needs draft", "Needs email address"], key="rec_filter")
    shown = [kit for kit in kits if query in f"{kit['company']} {kit['title']}".casefold()
             and (view == "All jobs" or view == "Draft ready" and kit.get("email")
                  or view == "Needs draft" and not kit.get("email") or view == "Needs email address" and not kit.get("recruiter"))]
    if kits and not shown:
        st.info("No outreach drafts match that search.")
    for start in range(0,len(shown),2):
        columns = st.columns(2, gap="medium")
        for column, kit in zip(columns,shown[start:start+2]):
            number = number_for(kit["url"], user)
            with column, st.container(key=f"rec_card_{number}"):
                st.markdown(f"<div class='du-job-head'>{logo(kit['company'])}<div><b>{html.escape(kit['company'])}</b><small>{html.escape(kit['title'])}</small></div></div>"
                            f"<div class='rec-tags'>{badge('Draft ready' if kit.get('email') else 'Needs draft','ready' if kit.get('email') else 'pending')}{badge('Address available' if kit.get('recruiter') else 'Needs address','ready' if kit.get('recruiter') else 'pending')}</div>", unsafe_allow_html=True)
                with st.expander("Review recruiter email", expanded=len(shown)==1):
                    email_box(user, kit, number)
                    if st.button("Rewrite draft" if kit["email"] else "Write draft", icon=":material/auto_awesome:", key=f"mail_new_{number}"):
                        with st.spinner("Preparing and checking the draft"):
                            problem = prepare_draft(user, kit)
                        if problem:
                            st.error(problem)
                        else:
                            _ = st.session_state.pop(f"mail_{number}", None)
                            st.rerun()
