import os
import tempfile
import streamlit as st
from resume_reader import read_resume, look_at_layout, SUPPORTED_TYPES
from resume_parts import split_resume
from account import current_user, has_basics, save_profile


def read_uploaded_file(uploaded):
    # Save the upload to a temporary file for one second, read it, then delete it (privacy!)
    suffix = "." + uploaded.name.split(".")[-1].lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp:
        temp.write(uploaded.getvalue())
        temp_path = temp.name
    resume_text, error = read_resume(temp_path)
    facts = {} if error else look_at_layout(temp_path)
    os.remove(temp_path)
    return resume_text, facts, error


@st.dialog("Let's find your North Star ⭐", width="large")
def show_upload_dialog():
    st.markdown(
        "<div class='dlg-steps'>"
        "<span class='dlg-step on'>1 · Upload</span><span class='dlg-line'></span>"
        "<span class='dlg-step'>2 · Discover</span><span class='dlg-line'></span>"
        "<span class='dlg-step'>3 · Match</span>"
        "</div>",
        unsafe_allow_html=True,
    )

    # Already uploaded earlier? Offer to continue with it
    if st.session_state.get("resume_text"):
        st.info(f"📄 You already uploaded **{st.session_state['file_name']}**.")
        if st.button("Continue with this resume →", type="primary", width="stretch"):
            st.session_state["go_find"] = True
            st.rerun()
        st.caption("Or upload a different one below:")

    uploaded = st.file_uploader(
        "Drop your resume here",
        type=SUPPORTED_TYPES,
        help="PDF, Word, TXT, Markdown or RTF",
    )
    st.caption("We read the file once, then delete it. The words are saved in your private profile, and you can delete them any time.")

    if uploaded is None:
        return

    if st.session_state.get("file_id") != uploaded.file_id:
        with st.spinner("✨ Reading your resume and mapping your skills..."):
            resume_text, facts, error = read_uploaded_file(uploaded)

        if error:
            st.error(error)
            return

        st.session_state["file_id"] = uploaded.file_id
        st.session_state["file_name"] = uploaded.name
        st.session_state["resume_text"] = resume_text
        # Build the profile from the resume. The file is gone, only the words are kept
        save_profile(current_user(), {**split_resume(resume_text), "file_name": uploaded.name, "facts": facts})
        _ = st.session_state.pop("results", None)
        st.session_state["tailored"] = {}

    # Close the popup and go to the results page
    st.session_state["go_find"] = True
    st.rerun()


def open_upload_dialog(from_profile=False):
    # The door to a search: 1. sign in, 2. answer the questions once, 3. upload the resume
    # On My profile the resume can come first: the questions wait there under "Application answers"
    user = current_user()
    if user is None:
        st.session_state["gate_step"] = "create"  # new visitors need an account first
        st.switch_page("views/sign_in.py")
    elif not has_basics(user) and not from_profile:
        st.switch_page("views/questions.py")
    else:
        show_upload_dialog()
