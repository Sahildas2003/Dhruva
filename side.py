"""The side bar for people who are signed in: every tool, the bell, and your name at the bottom."""
import html
import streamlit as st
from account import load_applications, person_name, person_photo, sign_out
from kit import harvest, nice_date, number_for
import sender
from theme import logo_html
from upload_dialog import open_upload_dialog

SIDE_CSS = """
<style>
[data-testid="stSidebar"][data-collapsed="false"] { width: 272px !important; min-width: 272px !important; max-width: 272px !important; }
[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #E2E6F0; }
[data-testid="stSidebarHeader"] { height: 2.4rem; padding: 0.4rem 0.6rem 0; margin: 0; }
[data-testid="stSidebarContent"] { padding: 0 !important; }
[data-testid="stSidebarUserContent"] { padding: 0 0.9rem 6rem !important; }
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] { gap: 0.15rem; }
[data-testid="stSidebar"] .brand { font-size: 1.45rem; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { margin-bottom: 0; }
.st-key-side_top { margin-bottom: 0.7rem; }
.st-key-side_search { margin: 0.2rem 0 0.8rem; }

/* The links */
[data-testid="stSidebar"] [data-testid="stPageLink"] a { justify-content: flex-start; gap: 0.65rem; padding: 0.5rem 0.8rem; border-radius: 12px; color: #334155; }
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover { background: #F5F6FA; }
[data-testid="stSidebar"] [data-testid="stPageLink"] a:not(:hover) { background: transparent; }
[data-testid="stSidebar"] .st-key-side_now [data-testid="stPageLink"] a { background: #EEF2FF; }
[data-testid="stSidebar"] .st-key-side_now [data-testid="stPageLink"] a :is(p, span) { color: #3730A3 !important; font-weight: 600; }
[data-testid="stSidebar"] [data-testid="stPageLink"] p { font-size: 0.97rem; }

/* The bell and the person */
.st-key-side_bell button { border: none; background: transparent; padding: 0.3rem 0.5rem; color: #334155; }
.st-key-side_me { position: fixed; bottom: 0; left: 0; width: 271px !important; background: #FFFFFF; border-top: 1px solid #E2E6F0; padding: 0.6rem 0.9rem 0.8rem; z-index: 2; }
.st-key-side_me button { justify-content: flex-start; border: none; background: transparent; padding: 0.45rem 0.6rem; border-radius: 12px; color: #0F172A; }
.st-key-side_me button:hover, .st-key-side_bell button:hover { background: #F5F6FA; color: #3730A3; }
.st-key-side_me button > div, .st-key-side_me button > div > * { justify-content: flex-start; } .st-key-side_me button > div { flex: 1; }
[data-testid="stSidebar"] [data-testid="stExpander"] details { border: none; background: transparent; } [data-testid="stSidebar"] [data-testid="stExpander"] summary { padding: 0.5rem 0.8rem; border-radius: 12px; } [data-testid="stSidebar"] [data-testid="stExpander"] summary p { font-size: 0.97rem; font-weight: 500; }
.st-key-side_me button p { font-weight: 600; font-size: 0.97rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 150px; }
.st-key-side_me button::before { content: var(--initials); flex: none; width: 34px; height: 34px; margin-right: 0.65rem; border-radius: 50%; background: linear-gradient(135deg, #6366F1, #4338CA); color: #FFFFFF; font-weight: 700; font-size: 0.85rem; display: flex; align-items: center; justify-content: center; }
.note { border-bottom: 1px solid #EEF0F6; padding: 0.6rem 0; line-height: 1.45; color: #0F172A; min-width: 260px; } .note:last-child { border: none; } .note small { display: block; color: #64748B; }

[data-testid="stPopoverBody"] { background: #FFFFFF; border: 1px solid #E2E6F0; border-radius: 16px; }
[data-testid="stPopoverBody"] [data-testid="stPageLink"] a { justify-content: flex-start; }
.st-key-side_out button { justify-content: flex-start; border: none; background: transparent; padding: 0.3rem 0.5rem; }
.st-key-side_out button::before { content: none !important; }
[data-testid="stMainBlockContainer"] { padding-top: 0; }

/* Streamlit's top strip holds only the button that brings the bar back */
.stApp [data-testid="stHeader"] { display: block; background: transparent; height: 0; min-height: 0; }
.stApp [data-testid="stToolbar"] { height: 0; min-height: 0; }
[data-testid="stToolbarActions"], [data-testid="stAppDeployButton"], [data-testid="stMainMenu"], [data-testid="stStatusWidget"] { display: none !important; }
[data-testid="stExpandSidebarButton"] { position: fixed; top: 0.8rem; left: 0.8rem; z-index: 60; background: #FFFFFF; border: 1px solid #D5DAE8; border-radius: 10px; }
.stApp:has([data-testid="stExpandSidebarButton"]) [data-testid="stMainBlockContainer"] { padding-top: 4rem; }
</style>
"""

SAYS = {"Saved": "You saved a job at {}", "Ready": "Dhruva started your application for {}", "Applied": "You applied to {}", "Interview": "Interview with {}", "Offer": "You were selected at {}", "Closed": "{} said no this time"}


def initials(name):
    words = [word for word in name.split() if word[0].isalnum()]
    return "".join(word[0] for word in words[:1] + words[1:][-1:]).upper() or "D"


@st.fragment(run_every=15)
def bell(user):
    waiting = sum(
        kit["status"] == "Ready" and not kit.get("serial_waiting") and
        ((sender.progress(number_for(kit["url"], user)) or {}).get("state") in (*sender.NEEDS_YOU, "failed", "skip")
         or (kit.get("serial_job") and not sender.progress(number_for(kit["url"], user))))
        for kit in load_applications(user)
    )
    # A persistent clickable bell avoids dismissing the current question with a toast.
    with st.container(key="side_bell", width="content"):
        if st.button(str(waiting) if waiting else " ", key="notifications_open", icon=":material/notifications:", help="Open notifications"):
            st.switch_page("views/notifications.py")


def link(page, label, icon, now):
    # The page you are on gets a light purple background
    with st.container(key="side_now" if page == now else None):
        st.page_link(page, label=label, icon=f":material/{icon}:", width="stretch")


def show_side(user, pages, now):
    name = person_name(user)
    letters = initials(name).replace("\\", "").replace('"', "")
    st.markdown(SIDE_CSS, unsafe_allow_html=True)
    st.markdown(f"<style>.st-key-side_me button {{ --initials: \"{html.escape(letters)}\"; }}</style>", unsafe_allow_html=True)
    photo = person_photo(user)
    if photo:
        st.markdown(f"<style>.st-key-side_me button {{ --initials: ''; }} .st-key-side_me button::before {{ background: url({photo}) center / cover; }}</style>", unsafe_allow_html=True)
    with st.sidebar:
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", key="side_top"):
            st.markdown(f"<div class='brand'>{logo_html(34)}<span>Dhruva</span></div>", unsafe_allow_html=True, width="content")
            kits = load_applications(user)
            _ = harvest(user, kits)
            bell(user)
        if st.button("Start my search", type="primary", width="stretch", key="side_search"):
            open_upload_dialog()
        for page, label, icon in pages["main"]:
            link(page, label, icon, now)
        with st.expander("More", icon=":material/more_horiz:"):
            for page, label, icon in pages["more"]:
                link(page, label, icon, now)

        with st.container(key="side_me"), st.popover(name.replace("[", "").replace("]", ""), width="stretch"):
            st.text(user.removeprefix("mail:"))
            st.page_link(pages["profile"], label="Profile", icon=":material/person:", width="stretch")
            st.page_link(pages["settings"], label="Settings", icon=":material/settings:", width="stretch")
            if st.button("Sign out", icon=":material/logout:", key="side_out", width="stretch"):
                sign_out()
                st.switch_page(pages["home"])

    # On a phone the bar covers the page, so close it after a tap on a link.
    # This line is always on the page: if it came and went, everything below it would be rebuilt and typed words lost
    st.html(f"<script>/* {now.url_path} */ if (window.innerWidth < 769) {{ const shut = document.querySelector('[data-testid=\"stSidebar\"][data-collapsed=\"false\"] [data-testid=\"stSidebarCollapseButton\"] button'); if (shut) shut.click(); }}</script>", unsafe_allow_javascript=True)
