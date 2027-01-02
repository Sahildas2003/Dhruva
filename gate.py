import streamlit as st
from theme import logo_html
from icons import icon
from account import google_ready, google_only, on_my_computer, clean_email, find_person, create_account, check_password

# The sign-in page. app.py shows it when a visitor opens a page that needs an account
GATE_CSS = """
<style>
/* ---------- The sky fills the whole screen ---------- */
.stApp { background: #0B0A20; --x: 70%; --y: 36%; }  /* --x and --y: where the star sits */
[data-testid="stMain"], [data-testid="stAppViewContainer"] { background: transparent; }
.sky { position: fixed; inset: 0; overflow: hidden; z-index: 0; pointer-events: none;
    background: radial-gradient(circle at var(--x) var(--y), #4F46E5 0%, #2E2A78 24%, #17143A 52%, #0B0A20 82%); }
.wheel { position: absolute; left: var(--x); top: var(--y); width: 1700px; height: 1700px; margin: -850px 0 0 -850px; animation: spin 240s linear infinite; }
.wheel circle { fill: none; stroke-linecap: round; }
.pole { position: absolute; left: var(--x); top: var(--y); width: 110px; height: 110px; margin: -55px 0 0 -55px; animation: pulse 3.5s ease-in-out infinite; }
.shoot { position: absolute; width: 150px; height: 2px; border-radius: 2px; background: linear-gradient(90deg, transparent, #FFFFFF); opacity: 0; animation: shoot 11s ease-in infinite; }
.shoot.a { left: 38%; top: 8%; }
.shoot.b { left: 62%; top: 3%; animation-delay: 6s; }
.hills { position: absolute; left: 0; right: 0; bottom: 0; width: 100%; height: 30vh; }

/* Jobs travel around the star, like planets */
.orbit { position: absolute; left: var(--x); top: var(--y); width: 0; height: 0; animation: spin 48s linear infinite; }
.orbit.slow { animation-duration: 80s; animation-direction: reverse; }
.arm { position: absolute; }
.planet { transform: translate(-50%, -50%); width: max-content; }
.planet div { animation: spin 48s linear infinite reverse; background: rgba(255, 255, 255, 0.96); color: #0F172A; border-radius: 16px; padding: 0.6rem 0.9rem; box-shadow: 0 16px 34px -12px rgba(0, 0, 0, 0.65); font-size: 0.86rem; line-height: 1.35; }
.orbit.slow .planet div { animation-duration: 80s; animation-direction: normal; }
.planet b { display: block; font-size: 0.92rem; }
.planet span { color: #047857; font-weight: 600; }
.sky-text { position: absolute; left: 50%; right: 5%; bottom: 7vh; text-align: center; color: #FFFFFF; }
.sky-title { font-family: 'Fraunces', Georgia, serif; font-size: clamp(2rem, 3.6vw, 3.4rem); font-weight: 700; line-height: 1.08; }
.sky-title em { font-style: normal; color: #FCD34D; }
.sky-note { color: #C7D2FE; font-size: 0.85rem; margin-top: 0.7rem; }

/* ---------- The sign-in card ---------- */
[data-testid="stMainBlockContainer"] { position: relative; z-index: 1; max-width: 100vw; padding: 1.5rem 1.2rem 1.5rem 7vw; min-height: 100vh; }
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] { min-height: calc(100vh - 3rem); justify-content: center; }
.st-key-gate_card { position: relative; z-index: 2; width: 100%; max-width: 420px; background: #FFFFFF; border-radius: 28px; padding: 2rem; gap: 0.8rem; box-shadow: 0 0 0 8px rgba(255, 255, 255, 0.1), 0 40px 90px -20px rgba(0, 0, 0, 0.75); animation: arrive 0.7s ease-out; }
.gate-brand { display: flex; align-items: center; gap: 0.7rem; font-family: 'Fraunces', Georgia, serif; font-size: 1.35rem; font-weight: 700; color: #0F172A; margin-bottom: 1rem; }
.gate-brand img { border-radius: 10px; }
.gate-title { font-family: 'Fraunces', Georgia, serif; font-size: 2.1rem; font-weight: 700; color: #0F172A; line-height: 1.1; margin-bottom: 0.35rem; }
.gate-sub { color: #475569; line-height: 1.5; overflow-wrap: anywhere; }
.st-key-gate_card button { min-height: 2.9rem; border-radius: 14px; }
.st-key-gate_create button { background: #EEF2FF; border-color: #C7D2FE; color: #3730A3; }
.st-key-gate_card [data-testid="stForm"] { border: 0; padding: 0; }
.gate-or { display: flex; align-items: center; gap: 0.8rem; color: #64748B; font-size: 0.85rem; }
.gate-or::before, .gate-or::after { content: ''; flex: 1; border-top: 1px solid #E2E8F0; }
.gate-safe { display: flex; align-items: flex-start; gap: 0.5rem; color: #64748B; font-size: 0.84rem; line-height: 1.4; }
.gate-safe svg { flex-shrink: 0; margin-top: 0.1rem; }

@keyframes spin { to { transform: rotate(360deg); } }
@keyframes pulse { 0%, 100% { transform: scale(1); filter: drop-shadow(0 0 14px #FCD34D); } 50% { transform: scale(1.16); filter: drop-shadow(0 0 36px #FCD34D); } }
@keyframes shoot { 0%, 88% { opacity: 0; transform: rotate(28deg) translateX(0); } 90% { opacity: 1; } 97%, 100% { opacity: 0; transform: rotate(28deg) translateX(480px); } }
@keyframes arrive { from { opacity: 0; transform: translateY(26px); } }

/* Half-screen windows: move the star right and keep the jobs close to it */
@media (max-width: 1150px) {
    .stApp { --x: 77%; --y: 31%; }
    .orbit { scale: 0.68; }
    .orbit.slow { display: none; }
    [data-testid="stMainBlockContainer"] { padding-left: 4vw; }
    .st-key-gate_card { max-width: 390px; padding: 1.7rem; }
    .sky-text { left: 55%; right: 3%; }
    .sky-title { font-size: 2rem; }
}
/* Phones: only the sky behind the card */
@media (max-width: 720px) {
    .orbit, .sky-text { display: none; }
    .stApp { --x: 82%; --y: 9%; }
    .pole { width: 70px; height: 70px; margin: -35px 0 0 -35px; }
    [data-testid="stMainBlockContainer"] { padding: 1rem; }
    .st-key-gate_card { max-width: 440px; margin: 0 auto; }
}
/* Some people get dizzy from movement and switch it off on their computer */
@media (prefers-reduced-motion: reduce) { .sky *, .st-key-gate_card { animation: none !important; } }
</style>
"""

# Made-up examples, only for decoration: role, match, x and y distance from the star
NEAR = [("ML Engineer", "80% match", 0, -185), ("Data Analyst", "75% match", 160, 95), ("Backend Developer", "83% match", -160, 95)]
FAR = [("Cloud Engineer", "71% match", 330, 0), ("UX Designer", "78% match", -330, 0)]


def orbit(jobs, speed=""):
    planets = "".join(
        f"<div class='arm' style='left:{x}px;top:{y}px'><div class='planet'><div><b>{role}</b><span>{match}</span></div></div></div>"
        for role, match, x, y in jobs
    )
    return f"<div class='orbit {speed}'>{planets}</div>"


def trails_html():
    # Star trails: in a long photo of the night sky, every star draws a circle around the pole star (Dhruva)
    trails = ""
    for i in range(40):
        r = 75 + i * 19
        length = 6.283 * r
        dash = length * (0.05 + (i * 7 % 11) / 60)
        color = ("#C7D2FE", "#A5B4FC", "#FDE68A", "#FFFFFF")[i % 4]
        trails += (
            f"<circle cx='850' cy='850' r='{r}' stroke='{color}' stroke-width='{1 + i % 3 * 0.6}' opacity='{0.22 + (i * 5 % 7) / 16:.2f}' "
            f"stroke-dasharray='{dash:.0f} {length / 2 - dash:.0f}' stroke-dashoffset='{i * 137 % 900}'/>"
        )
    return f"<svg class='wheel' viewBox='0 0 1700 1700' aria-hidden='true'>{trails}</svg>"


def sky_html():
    return (
        "<div class='sky' aria-hidden='true'>"
        f"{trails_html()}<i class='shoot a'></i><i class='shoot b'></i>"
        "<svg class='pole' viewBox='0 0 64 64'><path fill='#FDE68A' d='M32 0 35.5 28.5 64 32 35.5 35.5 32 64 28.5 35.5 0 32 28.5 28.5z'/></svg>"
        "<svg class='hills' viewBox='0 0 1440 300' preserveAspectRatio='none'>"
        "<path fill='#1E1B4B' d='M0 190 170 95 300 165 470 60 650 170 820 85 990 175 1170 70 1310 150 1440 100V300H0z'/>"
        "<path fill='#13112F' d='M0 245 210 160 380 230 600 140 790 235 1010 155 1220 240 1440 175V300H0z'/>"
        "<path fill='#0B0A20' d='M0 285 260 225 520 280 800 220 1080 285 1440 235V300H0z'/></svg>"
        f"{orbit(NEAR)}{orbit(FAR, 'slow')}"
        "<div class='sky-text'><div class='sky-title'>The sky moves.<br><em>Your star doesn't.</em></div>"
        "<div class='sky-note'>Example jobs, shown for decoration</div></div></div>"
    )


def heading(title, sub):
    st.markdown(f"<div class='gate-brand'>{logo_html(38)}<span>Dhruva</span></div><div class='gate-title'>{title}</div>", unsafe_allow_html=True)
    # The visitor's own email can be in here, so it goes in as plain text, never as HTML
    st.text(sub)


def go(step):
    st.session_state["gate_step"] = step


def google_button():
    if google_ready():
        st.button("Continue with Google", width="stretch", on_click=st.login, key="gate_google")
    elif on_my_computer():
        # Only the owner, on localhost, can ever see this
        st.caption("Google sign-in isn't set up yet. Check .streamlit/secrets.toml.")


def show_email():
    # Step 1: who are you?
    heading("Welcome", "Sign in, or create your free account.")
    if st.session_state.pop('password_reset_done', False):
        st.success('Password updated. Sign in with your new password. Previous sessions have been signed out.')
    google_button()
    st.markdown("<div class='gate-or'>or</div>", unsafe_allow_html=True)
    with st.form("email_form", border=False):
        typed = st.text_input("Email", placeholder="name@gmail.com", autocomplete="email")
        sent = st.form_submit_button("Continue with email", type="primary", width="stretch")
    if sent:
        email = clean_email(typed)
        if not email:
            st.error("Please enter a full email, like name@gmail.com.")
        else:
            # Look in the notebook: do we know this person?
            st.session_state["gate_email"] = email
            go({"password": "password", "google": "google"}.get(find_person(email), "create"))
            st.rerun()
    st.button("New to Dhruva? Create account", width="stretch", on_click=go, args=("create",), key="gate_create")
    st.button('Forgot password?', type='tertiary', on_click=go, args=('forgot',), key='gate_forgot_email')


def show_password():
    # Step 2 for people we know
    email = st.session_state["gate_email"]
    heading("Welcome back", email)
    with st.form("password_form", border=False):
        password = st.text_input("Password", type="password", autocomplete="current-password")
        sent = st.form_submit_button("Sign in", type="primary", width="stretch")
    if sent:
        problem = check_password(email, password)
        if problem:
            st.error(problem)
        else:
            st.rerun()
    st.button("← Use a different email", type="tertiary", on_click=go, args=("email",), key="gate_back")
    st.button('Forgot password?', type='tertiary', on_click=go, args=('forgot',), key='gate_forgot_password')


def show_create():
    # Step 2 for new people
    heading("Create account", "It takes less than a minute.")
    with st.form("create_form", border=False):
        name = st.text_input("Your name", autocomplete="name", max_chars=80)
        email = st.text_input("Email", value=st.session_state.get("gate_email", ""), autocomplete="email")
        password = st.text_input("Password", type="password", autocomplete="new-password", help="At least 8 characters")
        sent = st.form_submit_button("Create account", type="primary", width="stretch")
    if sent:
        problem = create_account(name, email, password)
        if problem:
            st.error(problem)
        else:
            st.rerun()
    st.markdown(f"<div class='gate-safe'>{icon('lock', 16)}<span>We never store your real password, only a scrambled copy.</span></div>", unsafe_allow_html=True)
    st.caption('Use an email inbox you can access. Password-reset links are sent to that address.')
    st.button("Already have an account? Sign in", type="tertiary", width="stretch", on_click=go, args=("email",), key="gate_back")


def show_google():
    # Step 2 for people who joined with Google
    heading("Welcome back", "You joined with Google, so use the Google button.")
    google_button()
    st.button("← Use a different email", type="tertiary", on_click=go, args=("email",), key="gate_back")


def leave_reset(step):
    st.session_state.pop('password_reset_token', None)
    go(step)


def show_forgot():
    from mailer import mail_ready
    from password_reset import request_reset, CONFIRMATION, UNAVAILABLE
    heading('Forgot your password?', "We'll email you a link to choose a new one.")
    ready = mail_ready()
    if not ready:
        st.info(UNAVAILABLE)
    with st.form('forgot_password_form', border=False):
        email = st.text_input('Email', value=st.session_state.get('gate_email', ''), autocomplete='email')
        sent = st.form_submit_button('Send reset link', type='primary', width='stretch', disabled=not ready)
    if sent:
        with st.spinner('Requesting your reset link…'):
            problem = request_reset(email)
        if problem:
            st.error(problem)
        else:
            st.success(CONFIRMATION)
    st.caption('Joined with Google? Continue with Google instead; your Google password is managed by Google.')
    st.button('← Back to sign in', type='tertiary', on_click=leave_reset, args=('email',), key='forgot_back')


def show_reset():
    from password_reset import valid_reset, reset_password, INVALID
    heading('Choose a new password', 'Your reset link works once and expires after 20 minutes.')
    token = st.session_state.get('password_reset_token', '')
    if not valid_reset(token):
        st.warning(INVALID)
        st.button('Request a new reset link', type='primary', on_click=leave_reset, args=('forgot',), key='reset_request_again')
        return
    with st.form('reset_password_form', border=False):
        password = st.text_input('New password', type='password', autocomplete='new-password', max_chars=128, help='8 to 128 characters')
        confirm = st.text_input('Confirm new password', type='password', autocomplete='new-password', max_chars=128)
        sent = st.form_submit_button('Reset password', type='primary', width='stretch')
    if sent:
        if password != confirm:
            st.error('The passwords do not match.')
        else:
            with st.spinner('Updating your password…'):
                problem = reset_password(token, password)
            if problem:
                st.error(problem)
            else:
                st.session_state.clear()
                st.session_state['password_reset_done'] = True
                st.session_state['gate_step'] = 'email'
                st.rerun()


STEPS = {"email": show_email, "password": show_password, "create": show_create, "google": show_google, 'forgot': show_forgot}


def show_gate():
    st.markdown(GATE_CSS, unsafe_allow_html=True)
    st.markdown(sky_html(), unsafe_allow_html=True)
    with st.container(key="gate_card"):
        if 'password_reset_token' in st.session_state:
            show_reset()
        elif google_only():
            heading("Welcome to Dhruva", "Sign in with your Google account to get started.")
            google_button()
            if not google_ready():
                st.info("Sign-in is being prepared. Please try again shortly.")
        else:
            STEPS[st.session_state.get("gate_step", "email")]()
        if st.button("← Back to the website", type="tertiary", key="gate_home"):
            st.session_state.pop('password_reset_token', None)
            st.session_state['gate_step'] = 'email'
            st.switch_page("views/home.py")
