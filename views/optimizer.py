import streamlit as st
from flow import FLOW_CSS, page_header

st.markdown(FLOW_CSS, unsafe_allow_html=True)
page_header("Job Optimizer", "Coming soon", "This will read your LinkedIn profile text and show what to change, so more recruiters find you.")
with st.container(border=True):
    st.markdown("**You can already do this today:** your ATS check shows what to fix in your resume. The same fixes help your LinkedIn profile.")
    if st.button("Open my ATS check", type="primary", key="opt_ats"):
        st.session_state["builder_tab"] = "ATS check"
        st.switch_page("views/resume_builder.py")
