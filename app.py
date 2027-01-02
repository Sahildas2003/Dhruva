import streamlit as st
from theme import CUSTOM_CSS, logo_html
from account import current_user, has_basics, load_profile, load_applications, google_ready, remember_google, hand_over_ticket
from gate import show_gate
from resume_parts import join_resume
from side import show_side

st.set_page_config(
    page_title="Dhruva · Your guiding star for the job hunt",
    page_icon="assets/favicon.png",
    layout="wide",
)

# The same clothes (CSS) for every page
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ---------- The rooms of our house ----------
home = st.Page("views/home.py", title="Home", icon=":material/home:", default=True)
how = st.Page("views/how_it_works.py", title="How it works", icon=":material/lightbulb:")
jobs = st.Page("views/jobs.py", title="Jobs", icon=":material/work:")
about = st.Page("views/about.py", title="About", icon=":material/person:")
# Hidden rooms: the step-by-step journey, reached only by buttons
discover = st.Page("views/discover.py", title="Discover", icon=":material/auto_awesome:", visibility="hidden")
search = st.Page("views/search.py", title="Search", icon=":material/search:", visibility="hidden")
matches = st.Page("views/matches.py", title="Your matches", icon=":material/star:", visibility="hidden")
tailor_page = st.Page("views/tailor_page.py", title="Tailor", icon=":material/edit_document:", visibility="hidden")
sign_in = st.Page("views/sign_in.py", title="Sign in", icon=":material/login:", visibility="hidden")
profile = st.Page("views/profile.py", title="My profile", icon=":material/badge:", visibility="hidden")
builder = st.Page("views/resume_builder.py", title="Resume Builder", icon=":material/description:", visibility="hidden")
letters = st.Page("views/letters.py", title="Cover Letter", icon=":material/edit_note:", visibility="hidden")
recruiters = st.Page("views/recruiters.py", title="Recruiter Email Agent", icon=":material/mail:", visibility="hidden")
optimizer = st.Page("views/optimizer.py", title="Job Optimizer", icon=":material/travel_explore:", visibility="hidden")
questions = st.Page("views/questions.py", title="Your answers", icon=":material/checklist:", visibility="hidden")
journey = st.Page("views/tracker.py", title="Job Tracker", icon=":material/route:", visibility="hidden")
files = st.Page("views/files.py", title="My Files", icon=":material/folder:", visibility="hidden")
apply = st.Page("views/apply.py", title="Auto Apply", icon=":material/stacks:", visibility="hidden")

notifications = st.Page("views/notifications.py", title="Notifications", icon=":material/notifications:", visibility="hidden")
schedule = st.Page("views/schedule.py", title="Scheduled Apply", icon=":material/schedule:", visibility="hidden")

page = st.navigation([home, how, jobs, about, discover, search, matches, tailor_page, sign_in, profile, questions, journey, files, apply, builder, letters, recruiters, optimizer, schedule, notifications], position="hidden")

# Read recovery links before the normal sign-in/onboarding redirect. Remove the
# token from the address bar; it remains only in this browser session's memory.
if 'reset' in st.query_params:
    links = st.query_params.get_all('reset')
    st.session_state['password_reset_token'] = links[0] if len(links) == 1 and len(links[0]) <= 128 else ''
    del st.query_params['reset']
if 'password_reset_token' in st.session_state:
    show_gate()
    st.stop()

# ---------- The front door ----------
# Everyone can look at the shop window. The tools behind it need an account
user = current_user()
SHOP_WINDOW = [home, how, jobs, about]
if user is None and page not in SHOP_WINDOW:
    show_gate()
    st.stop()

# After a refresh, take the resume back out of the saved profile
if user and not st.session_state.get("resume_text"):
    saved = load_profile(user)
    if saved:
        st.session_state["resume_text"] = join_resume(saved)
        st.session_state["file_name"] = saved.get("file_name", "your resume")

# The upload popup is done: go to the profile, or start the search
if st.session_state.pop("go_find", False):
    st.switch_page(profile if st.session_state.pop("after_upload", "") == "profile" else discover)

# Right after signing in: ask the questions if they aren't answered yet. A refresh never asks again
if user and not st.session_state.get("welcomed"):
    st.session_state["welcomed"] = True
    just_signed_in = bool(st.session_state.get("give_ticket"))
    if google_ready() and getattr(st.user, "is_logged_in", False):
        just_signed_in = remember_google(st.user.email, st.user.get("name"))
    if just_signed_in and page != questions and not has_basics(user):
        st.switch_page(questions)

# Just signed in with a password? Go to Home instead of the account page
if page == sign_in and st.session_state.get("give_ticket"):
    st.switch_page(home)

# After a password sign-in, keep the person signed in when they refresh
hand_over_ticket()

# Leaving the laptop early also forgets which extra questions it was asking
if page != questions:
    _ = st.session_state.pop("q_only", None)

# The questions fill the whole screen, so they don't need the menu
if page == questions:
    page.run()
    st.stop()

# ---------- The menu ----------
if user:
    import scheduler
    if scheduler.load_schedule(user).get("enabled") or any(kit.get("serial_waiting") for kit in load_applications(user)):
        scheduler.start_runner()
    # Signed in: everything is in the side bar
    show_side(user, {
        "main": [(home, "Home", "home"), (jobs, "Jobs", "work"), (builder, "Resume Builder", "description"), (profile, "Profile", "person"),
                 (optimizer, "Job Optimizer", "travel_explore"), (journey, "Job Tracker", "route"), (files, "My Files", "folder"), (letters, "Cover Letter", "edit_note"),
                 (apply, "Auto Apply", "send"), (schedule, "Scheduled Apply", "schedule"), (recruiters, "Recruiter Email Agent", "mail")],
        "more": [(how, "How it works", "lightbulb"), (about, "About", "info")],
        "profile": profile, "settings": sign_in, "home": home,
    }, page)
else:
    # A visitor: the menu stays on top, like a shop window
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", key="nav"):
        st.markdown(f"<div class='brand'>{logo_html(36)}<span>Dhruva</span></div>", unsafe_allow_html=True, width="content")
        with st.container(horizontal=True, vertical_alignment="center", width="content", key="nav_links"):
            st.page_link(home, label="Home", width="content")
            st.page_link(how, label="How it works", width="content")
            st.page_link(jobs, label="Jobs", width="content")
            st.page_link(about, label="About", width="content")
        with st.container(horizontal=True, vertical_alignment="center", width="content", key="nav_actions"):
            if st.button("Log in", type="tertiary", key="nav_login"):
                st.session_state["gate_step"] = "email"
                st.switch_page(sign_in)
            if st.button("Start free", type="primary", key="nav_start"):
                st.session_state["gate_step"] = "create"
                st.switch_page(sign_in)
    st.markdown("<div class='nav-line'></div>", unsafe_allow_html=True)

page.run()

# The "Built by" line is only on Home and How it works
if page in [home, how]:
    st.markdown(
        f"<div class='footer'>{logo_html(22)}<span>Built by Sahil Das · © 2027 Dhruva</span></div>",
        unsafe_allow_html=True,
    )
