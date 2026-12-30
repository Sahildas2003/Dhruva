"""Clickable, durable application notifications."""
import streamlit as st
import sender
from account import current_user, load_applications
from kit import number_for, nice_date, manual_application_links
from orbit_ui import install, hero
from logos import logo, logo_css
from html import escape

user = current_user()
install()
hero("Notifications", "Open an application that needs your attention and continue exactly where you left off.", "apply")
kits = load_applications(user)
pending = []
for kit in kits:
    if kit["status"] != "Ready" or kit.get("serial_waiting"):
        continue
    number = number_for(kit["url"], user)
    now = sender.progress(number) or {}
    if now.get("state") in (*sender.NEEDS_YOU, "failed", "skip") or (not now and kit.get("serial_job")):
        pending.append((kit, number, now))

actionable = sum(not sender.terminal_policy(now) for _, _, now in pending)
st.subheader(f"Application notifications · {len(pending)}")
st.caption(f"{actionable} need your input")
if not pending:
    st.info("You're all caught up.")
st.markdown(logo_css({kit["company"] for kit, _, _ in pending}), unsafe_allow_html=True)
for kit, number, now in pending:
    with st.container(border=True):
        st.markdown(f'<div class="du-job-head">{logo(kit["company"])}<div><b>{escape(kit["company"])}</b><small>{escape(kit["title"])}</small></div></div>', unsafe_allow_html=True)
        text = sender.SAYS.get(now.get("state"), "Ready to resume")
        st.caption("Employer restriction · no automatic submission" if sender.terminal_policy(now) else text)
        if st.button("Open notification", key=f"notification_{number}", icon=":material/arrow_forward:", type="primary", width="stretch"):
            st.session_state["apply_go"] = "Applications"
            st.session_state["recovery_job"] = number
            st.switch_page("views/apply.py")
        if now.get("state") in ("skip", "failed", "document", "unsure", "robot", "window", "policy_clear"):
            if now.get("state") == "unsure":
                st.caption("Check for a confirmation before applying again.")
            manual_application_links(kit, "notification", user)

st.subheader("Recent activity")
for day, step, kit in sorted(((day, step, kit) for kit in kits for step, day in kit["dates"].items() if day),
                            key=lambda x: x[0], reverse=True)[:20]:
    with st.container(border=True):
        st.markdown(f"**{escape(kit['company'])}** · {escape(kit['title'])}")
        st.caption(f"{step} · {nice_date(day)}")
