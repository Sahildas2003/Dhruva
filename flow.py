import streamlit as st
from upload_dialog import open_upload_dialog

STEPS = ["Upload", "Discover", "Search", "Matches", "Tailor"]

FLOW_CSS = """
<style>
.flow { display: flex; align-items: center; gap: 0.6rem; margin: 0.8rem 0 2rem 0; }
.flow-step { display: flex; align-items: center; gap: 0.45rem; font-size: 0.9rem; font-weight: 600; color: #94A3B8; white-space: nowrap; }
.flow-dot { width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.8rem; border: 2px solid #CBD5E1; background: #FFFFFF; }
.flow-step.done { color: #059669; }
.flow-step.done .flow-dot { background: #059669; border-color: #059669; color: #FFFFFF; }
.flow-step.now { color: #4338CA; }
.flow-step.now .flow-dot { background: #4338CA; border-color: #4338CA; color: #FFFFFF; box-shadow: 0 0 0 5px rgba(67, 56, 202, 0.15); }
.flow-line { flex: 1; border-top: 2px dashed #CBD5E1; }
.flow-line.done { border-top: 2px solid #059669; }
.eyebrow { font-size: 0.8rem; font-weight: 600; letter-spacing: 0.14em; color: #4338CA; text-transform: uppercase; border-left: 3px solid #4338CA; padding-left: 0.6rem; margin-bottom: 0.6rem; }
.page-title { font-family: 'Fraunces', Georgia, serif; font-size: 3rem; font-weight: 700; color: #0F172A; line-height: 1.1; margin-bottom: 0.4rem; }
.page-sub { color: #475569; font-size: 1.15rem; margin-bottom: 1.5rem; max-width: 720px; }
.empty { text-align: center; background: #FFFFFF; border: 2px dashed #C7D2FE; border-radius: 24px; padding: 3rem 1rem; margin-top: 1rem; }
.empty .icon { font-size: 3rem; }
.empty h3 { font-family: 'Fraunces', Georgia, serif; color: #0F172A; margin: 0.5rem 0; }
.empty p { color: #475569; margin: 0; }
@media (max-width: 800px) {
    .flow-step span.name { display: none; }
    .page-title { font-size: 2.2rem; }
}
</style>
"""


def flow_bar(current):
    # The progress bar on top of every step page: done (green ✓) · now (indigo) · later (gray)
    parts = []
    for i, name in enumerate(STEPS):
        if i < current:
            state, mark = "done", "✓"
        elif i == current:
            state, mark = "now", str(i + 1)
        else:
            state, mark = "", str(i + 1)
        if i > 0:
            line_state = "done" if i <= current else ""
            parts.append(f"<span class='flow-line {line_state}'></span>")
        parts.append(f"<span class='flow-step {state}'><span class='flow-dot'>{mark}</span><span class='name'>{name}</span></span>")
    st.markdown(FLOW_CSS, unsafe_allow_html=True)
    st.markdown("<div class='flow'>" + "".join(parts) + "</div>", unsafe_allow_html=True)


def page_header(eyebrow, title, sub):
    st.markdown(f"<div class='eyebrow'>{eyebrow}</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='page-title'>{title}</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='page-sub'>{sub}</div>", unsafe_allow_html=True)


def need_resume():
    # Every step after Upload needs a resume. If there isn't one, invite the user to upload
    if st.session_state.get("resume_text"):
        return True
    st.markdown(
        "<style>.empty { text-align: center; background: #FFFFFF; border: 2px dashed #C7D2FE; border-radius: 24px; padding: 2.5rem 1rem; margin: 1rem 0; } .empty p { color: #475569; margin: 0; }</style>"
        "<div class='empty'><h3>Upload your resume first</h3>"
        "<p>Then Dhruva can find jobs that fit you.</p></div>",
        unsafe_allow_html=True,
    )
    with st.container(horizontal=True, horizontal_alignment="center"):
        if st.button("Upload my resume", type="primary", key="need_resume_upload"):
            open_upload_dialog()
    return False