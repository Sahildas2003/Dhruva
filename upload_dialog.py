import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
import streamlit as st
from resume_reader import read_upload, SUPPORTED_TYPES
from resume_parts import split_resume
from account import current_user, has_basics, save_profile


def read_uploaded_file(uploaded):
    if uploaded.size > 10 * 1024 * 1024:
        return None, {}, "Please upload a resume under 10 MB."
    suffix = "." + uploaded.name.rsplit(".", 1)[-1].lower()
    if suffix[1:] not in SUPPORTED_TYPES:
        return None, {}, "Please upload a supported resume file."
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp:
        temp_path = Path(temp.name)
        try:
            temp.write(uploaded.getvalue())
        except Exception:
            temp_path.unlink(missing_ok=True)
            raise
    try:
        if os.getenv("DHRUVA_HOSTED") != "1" and not os.getenv("K_SERVICE"):
            return read_upload(str(temp_path))
        # A malformed document must not consume the whole hosted web process.
        env = {key: value for key, value in os.environ.items()
               if key in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR")}
        try:
            result = subprocess.run([sys.executable, str(Path(__file__).with_name("resume_reader.py")), str(temp_path)],
                                    capture_output=True, text=True, timeout=25, env=env, check=True)
            return tuple(json.loads(result.stdout))
        except (subprocess.SubprocessError, ValueError, OSError):
            return None, {}, "This resume could not be read safely. Please export a smaller PDF or DOCX and try again."
    finally:
        temp_path.unlink(missing_ok=True)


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
        max_upload_size=10,
        help="PDF, Word, TXT, Markdown or RTF, up to 10 MB",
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
        st.session_state.pop("draft", None)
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
