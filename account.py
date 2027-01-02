import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from datetime import datetime, timezone
import requests
import streamlit as st
from db import already_there, open_db, secret

LOCAL_USER = "local-test-user"
COOKIE = "dhruva_session"   # the name of the entry ticket kept in the visitor's browser
STAY_DAYS = 14              # how long that ticket works
MAX_TRIES = 5               # wrong passwords allowed...
WAIT_SECONDS = 15 * 60      # ...before a 15 minute break
AI_PER_PERSON = 60          # how many times a day one person may ask Gemini
AI_FOR_PASSWORDS = 300      # the part of it that password accounts may use together: anybody can make those, so they can't empty it for everyone
NEW_PER_VISITOR = 3         # new password accounts from one internet address in 15 minutes...
NEW_TOGETHER = 30           # ...and from everybody together
TRIES_PER_VISITOR = 25      # wrong passwords from one internet address, for all emails together
AI_PER_DAY = 600            # and everybody together, so nobody can use up the key


# ---------- Who is using Dhruva? ----------
def google_ready():
    # True when .streamlit/secrets.toml holds both real Google values (not the empty template)
    try:
        auth = st.secrets["auth"]
        secret = auth["client_secret"].strip()
        return auth["client_id"].endswith(".apps.googleusercontent.com") and secret != "" and not secret.startswith("PASTE_")
    except Exception:
        return False


def on_my_computer():
    # True only when the page is opened as localhost, never on the public website
    if os.getenv("K_SERVICE") or os.getenv("DHRUVA_HOSTED") == "1":
        return False
    host = (st.context.url or "").split("//")[-1].split("/")[0].split(":")[0]
    return host in ("localhost", "127.0.0.1")


def google_only():
    return os.getenv("DHRUVA_GOOGLE_ONLY") == "1"


def current_user():
    # The person's account name, or None when nobody is signed in
    if google_ready() and getattr(st.user, "is_logged_in", False):
        if os.getenv("DHRUVA_HOSTED") != "1" or st.user.get("email_verified") is True:
            return st.user.email.lower()
    if google_only():
        return None
    if mail_user():
        # "mail:" keeps password accounts apart from Google accounts, even with the same email
        return "mail:" + mail_user()
    if google_ready():
        return None
    if on_my_computer() and st.session_state.get("local_user"):
        return LOCAL_USER
    return None


def sign_out():
    # Tear up the entry ticket, so the browser can't walk back in
    db = open_db()
    for token in (st.context.cookies.get(COOKIE), st.session_state.get("ticket")):
        if token:
            db.execute("DELETE FROM sessions WHERE token = ?", (fingerprint(token),))
    db.commit()
    db.close()
    google = google_ready() and getattr(st.user, "is_logged_in", False)
    if google:
        db = open_db()
        db.execute("INSERT INTO signed_out VALUES (?) ON CONFLICT DO NOTHING", (st.user.email.lower(),))
        db.commit()
        db.close()
    # Empty the whole locker, so the next person never sees this person's resume
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    if google:
        st.logout()


# ---------- The notebook where answers are kept ----------
def load_answers(user):
    db = open_db()
    row = db.execute('SELECT data FROM answers WHERE "user" = ?', (user,)).fetchone()
    db.close()
    return json.loads(row[0]) if row else {}


def save_answers(user, answers):
    db = open_db()
    db.execute(
        'INSERT INTO answers ("user", data, updated) VALUES (?, ?, ?) ON CONFLICT ("user") DO UPDATE SET data = excluded.data, updated = excluded.updated',
        (user, json.dumps(answers), datetime.now().isoformat(timespec="seconds")),
    )
    db.commit()
    db.close()


def has_basics(user):
    # Did they answer the questions that come right after sign-in?
    return "worked_gov" in load_answers(user)


def load_profile(user):
    db = open_db()
    row = db.execute('SELECT data FROM profiles WHERE "user" = ?', (user,)).fetchone()
    db.close()
    return json.loads(row[0]) if row else None


def save_profile(user, profile):
    db = open_db()
    db.execute('INSERT INTO profiles ("user", data, updated) VALUES (?, ?, ?) ON CONFLICT ("user") DO UPDATE SET data = excluded.data, updated = excluded.updated',
               (user, json.dumps(profile), datetime.now().isoformat(timespec="seconds")))
    db.commit()
    db.close()


def delete_profile(user):
    db = open_db()
    db.execute('DELETE FROM profiles WHERE "user" = ?', (user,))
    db.commit()
    db.close()


# ---------- The jobs you are applying to ----------
def load_applications(user):
    # Every job in the tracker, the newest change first
    db = open_db()
    rows = db.execute('SELECT data FROM applications WHERE "user" = ? ORDER BY updated DESC', (user,)).fetchall()
    db.close()
    return [json.loads(row[0]) for row in rows]


def save_application(user, job, connection=None):
    db = connection if connection is not None else open_db()
    try:
        db.execute('INSERT INTO applications ("user", url, data, updated) VALUES (?, ?, ?, ?) ON CONFLICT ("user", url) DO UPDATE SET data = excluded.data, updated = excluded.updated',
                   (user, job["url"], json.dumps(job), datetime.now(timezone.utc).isoformat()))
        if connection is None:
            db.commit()
    finally:
        if connection is None:
            db.close()


def delete_application(user, url):
    db = open_db()
    db.execute('DELETE FROM applications WHERE "user" = ? AND url = ?', (user, url))
    db.commit()
    db.close()


# ---------- A fair share of the AI for everyone ----------
def use_ai(user):
    """Reserve an AI request atomically, including a global daily budget."""
    if user is None:
        return "Please sign in first."
    day = datetime.now(timezone.utc).date().isoformat()
    online = bool(secret("DATABASE_URL"))
    db = open_db()
    try:
        if online:
            # Serialize the read-and-increment across all hosted web and worker replicas.
            db.execute("SELECT pg_advisory_xact_lock(?)", (241230609,))
        db.execute('INSERT INTO ai_global (day, times) SELECT ?, COALESCE(SUM(times), 0) FROM ai_use WHERE day = ? ON CONFLICT DO NOTHING', (day, day))
        mine = db.execute('SELECT times FROM ai_use WHERE "user" = ? AND day = ?', (user, day)).fetchone()
        everyone = db.execute('SELECT times FROM ai_global WHERE day = ?', (day,)).fetchone()[0]
        if online and mine and mine[0] >= AI_PER_PERSON:
            return "You've used today's AI help. It starts again tomorrow."
        if online and user.startswith("mail:"):
            others = db.execute("SELECT COALESCE(SUM(times), 0) FROM ai_use WHERE day = ? AND \"user\" LIKE ?", (day, "mail:%")).fetchone()[0]
            if others >= AI_FOR_PASSWORDS:
                return "Dhruva's AI is very busy today. Please try again tomorrow, or sign in with Google."
        if online and everyone >= AI_PER_DAY:
            return "Dhruva's AI is very busy today. Please try again tomorrow."
        db.execute('INSERT INTO ai_use ("user", day, times) VALUES (?, ?, 1) ON CONFLICT ("user", day) DO UPDATE SET times = ai_use.times + 1', (user, day))
        db.execute('UPDATE ai_global SET times = times + 1 WHERE day = ?', (day,))
        db.commit()
        return None
    finally:
        db.close()


def delete_account(user):
    # Remove everything: answers, the account itself and its entry tickets
    way = "password" if user.startswith("mail:") else "google"
    email = user.removeprefix("mail:")
    db = open_db()
    if secret("DATABASE_URL"):
        db.execute("SELECT pg_advisory_xact_lock(?)", (241230609,))
    day = datetime.now(timezone.utc).date().isoformat()
    db.execute('INSERT INTO ai_global (day, times) SELECT ?, COALESCE(SUM(times), 0) FROM ai_use WHERE day = ? ON CONFLICT DO NOTHING', (day, day))
    db.execute('DELETE FROM ai_use WHERE "user" = ?', (user,))
    db.execute('DELETE FROM cloud_commands WHERE "user" = ?', (user,))
    db.execute('DELETE FROM cloud_applications WHERE "user" = ?', (user,))
    db.execute('DELETE FROM schedules WHERE "user" = ?', (user,))
    db.execute('DELETE FROM schedule_runs WHERE "user" = ?', (user,))
    db.execute('DELETE FROM answers WHERE "user" = ?', (user,))
    db.execute('DELETE FROM profiles WHERE "user" = ?', (user,))
    db.execute('DELETE FROM applications WHERE "user" = ?', (user,))
    db.execute("DELETE FROM people WHERE email = ? AND way = ?", (email, way))
    if way == "password":
        db.execute("DELETE FROM sessions WHERE email = ?", (email,))
        db.execute("DELETE FROM password_resets WHERE email = ?", (email,))
    db.commit()
    db.close()


# ---------- Email and password accounts ----------
def clean_email(text):
    # "  Sahil@Gmail.com " -> "sahil@gmail.com". Returns None when it isn't an email
    email = (text or "").strip().lower()
    return email if len(email) <= 254 and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s.]+", email) else None


def scramble(password, salt):
    # One-way: a password becomes a scramble, but a scramble can't be turned back into the password
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()


def fingerprint(token):
    # The notebook keeps only a fingerprint of the ticket, never the ticket itself
    return hashlib.sha256(token.encode()).hexdigest()


def find_person(email):
    # How did this email join? "password", "google", or None for a new person
    db = open_db()
    ways = [row[0] for row in db.execute("SELECT way FROM people WHERE email = ?", (email,))]
    db.close()
    return "password" if "password" in ways else (ways[0] if ways else None)


def person_name(user):
    # The name for the side bar: from the account, or the first part of the email
    way = "password" if user.startswith("mail:") else "google"
    email = user.removeprefix("mail:")
    db = open_db()
    row = db.execute("SELECT name FROM people WHERE email = ? AND way = ?", (email.lower(), way)).fetchone()
    db.close()
    return (row and row[0]) or email.split("@")[0]


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_photo(link):
    # Google's picture, folded into the page as letters. None when it can't be loaded
    try:
        answer = requests.get(link, timeout=5)
        kind = answer.headers.get("Content-Type", "").split(";")[0]
        if answer.status_code == 200 and kind in ("image/jpeg", "image/png", "image/webp") and len(answer.content) < 500_000:
            return f"data:{kind};base64,{base64.b64encode(answer.content).decode()}"
    except requests.RequestException:
        pass
    return None


def person_photo(user):
    # The Gmail photo of someone who signed in with Google, or None
    if user.startswith("mail:") or not getattr(st.user, "is_logged_in", False):
        return None
    link = st.user.get("picture") or ""
    return fetch_photo(link) if re.fullmatch(r"https://[a-z0-9-]+\.googleusercontent\.com/[^\s\"'<>]+", link) else None


def remember_google(email, name):
    # Note who joined with Google. Returns True for a real sign-in, and False when they only refreshed the page
    db = open_db()
    new = db.execute("INSERT INTO people (email, way, name, joined) VALUES (?, 'google', ?, ?) ON CONFLICT DO NOTHING",
               (email.lower(), name or "", datetime.now().isoformat(timespec="seconds"))).rowcount
    back = db.execute("DELETE FROM signed_out WHERE email = ?", (email.lower(),)).rowcount
    db.commit()
    db.close()
    return new > 0 or back > 0


def visitor():
    # The visitor's internet address, as Cloudflare wrote it. None on your own computer
    try:
        return (st.context.headers.get("Cf-Connecting-Ip") or "").strip()[:60] or None
    except Exception:
        return None


def too_many(db, name, most):
    # Counts the last 15 minutes in the same small list as the wrong passwords
    db.execute("DELETE FROM tries WHERE at < ?", (time.time() - WAIT_SECONDS,))
    return db.execute("SELECT COUNT(*) FROM tries WHERE email = ?", (name,)).fetchone()[0] >= most


def create_account(name, email, password):
    # Returns an error message, or None when the account was made
    if google_only():
        return "Please use verified Google sign-in."
    if not name.strip():
        return "Please enter your name."
    if not clean_email(email):
        return "Please enter a full email, like name@gmail.com."
    if not 8 <= len(password) <= 128:
        return "Please use 8 to 128 characters in your password."
    email = clean_email(email)
    if find_person(email):
        return "This email already has an account. Please sign in instead."
    salt, who = secrets.token_hex(16), visitor()
    db = open_db()
    try:
        # Stops a robot from making hundreds of accounts
        if os.getenv("DHRUVA_HOSTED") == "1":
            if too_many(db, "new:all", NEW_TOGETHER) or (who and too_many(db, f"new:{who}", NEW_PER_VISITOR)):
                db.commit()
                return "Too many new accounts right now. Please wait 15 minutes, or use Google."
            for one in ("new:all", f"new:{who}")[:2 if who else 1]:
                db.execute("INSERT INTO tries VALUES (?, ?)", (one, time.time()))
        db.execute("INSERT INTO people VALUES (?, 'password', ?, ?, ?, ?)",
                   (email, name.strip()[:80], salt, scramble(password, salt), datetime.now().isoformat(timespec="seconds")))
        db.commit()
    except already_there():
        return "This email already has an account. Please sign in instead."
    finally:
        db.close()
    start_session(email)
    return None


def check_password(email, password):
    # Returns an error message, or None when the password is right
    if google_only():
        return "Please use verified Google sign-in."
    who = visitor()
    db = open_db()
    try:
        db.execute("DELETE FROM tries WHERE at < ?", (time.time() - WAIT_SECONDS,))
        tries = db.execute("SELECT COUNT(*) FROM tries WHERE email = ?", (email,)).fetchone()[0]
        if tries >= MAX_TRIES or (who and too_many(db, f"ip:{who}", TRIES_PER_VISITOR)):
            return "Too many wrong tries. Please wait 15 minutes and try again."
        row = db.execute("SELECT salt, password FROM people WHERE email = ? AND way = 'password'", (email,)).fetchone()
        if not row or len(password) > 128 or not hmac.compare_digest(scramble(password, row[0]), row[1]):
            db.execute("INSERT INTO tries VALUES (?, ?)", (email, time.time()))
            if who:
                db.execute("INSERT INTO tries VALUES (?, ?)", (f"ip:{who}", time.time()))
            return "That password isn't right. Please try again."
        db.execute("DELETE FROM tries WHERE email = ?", (email,))
    finally:
        db.commit()
        db.close()
    start_session(email)
    return None


def start_session(email):
    # Give the browser a random entry ticket, so a refresh doesn't sign the person out
    token = secrets.token_urlsafe(32)
    db = open_db()
    db.execute("DELETE FROM sessions WHERE ends < ?", (time.time(),))
    db.execute("INSERT INTO sessions VALUES (?, ?, ?)", (fingerprint(token), email, time.time() + STAY_DAYS * 86400))
    db.commit()
    db.close()
    st.session_state["mail_user"] = email
    st.session_state["ticket"] = token
    st.session_state["give_ticket"] = True


def mail_user():
    # The email of a person who signed in with a password, or None
    token = st.session_state.get("ticket") or st.context.cookies.get(COOKIE)
    if not token:
        return None
    db = open_db()
    try:
        row = db.execute("SELECT email FROM sessions WHERE token = ? AND ends > ?", (fingerprint(token), time.time())).fetchone()
    finally:
        db.close()
    if row:
        st.session_state["mail_user"] = row[0]
        st.session_state["ticket"] = token
        return row[0]
    # Account deletion or ticket expiry must also end an already-open browser session.
    if st.session_state.get("mail_user"):
        st.session_state.clear()
    return None


def hand_over_ticket():
    # Runs once after a password sign-in: puts the ticket in the visitor's browser
    if st.session_state.pop("give_ticket", False):
        secure = "; Secure" if os.getenv("DHRUVA_HOSTED") == "1" or os.getenv("K_SERVICE") or (st.context.url or "").startswith("https") else ""
        st.html(
            f"<script>document.cookie = '{COOKIE}={st.session_state['ticket']}; path=/; max-age={STAY_DAYS * 86400}; SameSite=Lax{secure}';</script>",
            unsafe_allow_javascript=True,
        )
