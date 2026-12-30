import streamlit as st
from flow import FLOW_CSS, page_header
from account import current_user, has_basics, delete_account, sign_out
from upload_dialog import open_upload_dialog

# My account. Visitors who aren't signed in never reach this page: app.py shows them the sign-in page
user = current_user()
answered = has_basics(user)
st.markdown(FLOW_CSS, unsafe_allow_html=True)

page_header("Settings", "Your account", "Your sign-in, your answers and your data, all in one place.")

with st.container(border=True, horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    with st.container(width="content", gap=None):
        st.caption("Signed in as")
        st.text(user.removeprefix("mail:"))
    if st.button("Sign out", key="account_out"):
        sign_out()
        st.switch_page("views/home.py")

with st.container(border=True, horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    with st.container(width="content", gap=None):
        st.caption("Your application answers")
        st.text("Saved. You can change them any time." if answered else "Not finished yet. It takes about two minutes.")
    if st.button("Edit my answers" if answered else "Answer the questions", key="account_answers"):
        st.session_state["answers_done"] = False
        st.switch_page("views/questions.py")

if st.button("Start my search →", type="primary", key="account_search"):
    open_upload_dialog()

st.write("")
with st.expander("Delete my data"):
    st.write("This removes your Dhruva account and every answer you saved. It can't be undone.")
    sure = st.checkbox("Yes, delete my account and answers")
    if st.button("Delete my data", disabled=not sure):
        delete_account(user)
        sign_out()
        st.switch_page("views/home.py")
