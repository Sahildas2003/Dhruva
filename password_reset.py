"""Email-only password recovery with expiring, single-use, hashed reset links."""
import html
import re
import secrets
import time
from urllib.parse import urlencode, urlsplit

from account import clean_email, fingerprint, scramble, visitor
from db import open_db, secret
from mailer import frame, mail_ready, send_mail

LIFETIME = 20 * 60
WINDOW = 15 * 60
LOCK = 270102001
UNAVAILABLE = "Password reset emails are temporarily unavailable. Please try again later."
INVALID = "This reset link has expired or has already been used. Request a new link."
CONFIRMATION = "If that email has a password account, we'll send a reset link. Check your inbox and spam folder."


def _lock(db):
    if secret('DATABASE_URL'):
        db.execute('SELECT pg_advisory_xact_lock(?)', (LOCK,))
    else:
        db.execute('BEGIN IMMEDIATE')


def _token_ok(token):
    return isinstance(token, str) and bool(re.fullmatch(r'[A-Za-z0-9_-]{43}', token))


def reset_url(token):
    # Never use a visitor-controlled Host header to build recovery links.
    base = secret('PASSWORD_RESET_URL') or 'https://app.dhruvaapply.com/sign_in'
    parsed = urlsplit(base)
    if (parsed.scheme != 'https' or not parsed.hostname or parsed.username
            or parsed.password or parsed.query or parsed.fragment):
        raise ValueError('Configure an HTTPS password reset URL without query parameters.')
    return base + '?' + urlencode({'reset': token})


def request_reset(address):
    """Return a service/input error, or the same result for known and unknown emails."""
    if not mail_ready():
        return UNAVAILABLE
    email = clean_email(address)
    if not email:
        return 'Please enter a valid email address.'
    raw = secrets.token_urlsafe(32)
    try:
        link = reset_url(raw)
    except ValueError:
        return UNAVAILABLE
    now, who = time.time(), visitor()
    names = [('reset:all', 30), ('reset:email:' + fingerprint(email), 3)]
    if who:
        names.append(('reset:ip:' + who, 10))
    db = open_db()
    try:
        _lock(db)
        db.execute('DELETE FROM password_resets WHERE ends <= ?', (now,))
        db.execute('DELETE FROM tries WHERE at < ?', (now - WINDOW,))
        if any(db.execute('SELECT COUNT(*) FROM tries WHERE email = ? AND at >= ?',
                          (name, now - WINDOW)).fetchone()[0] >= maximum for name, maximum in names):
            db.commit()
            return None
        for name, _ in names:
            db.execute('INSERT INTO tries (email, at) VALUES (?, ?)', (name, now))
        exists = db.execute("SELECT 1 FROM people WHERE email = ? AND way = 'password'", (email,)).fetchone()
        if exists:
            db.execute('DELETE FROM password_resets WHERE email = ?', (email,))
            db.execute('INSERT INTO password_resets (token, email, ends) VALUES (?, ?, ?)',
                       (fingerprint(raw), email, now + LIFETIME))
        db.commit()
    finally:
        db.close()
    if exists:
        text = ('Someone requested a password reset for your Dhruva account.\n\n'
                f'Choose a new password: {link}\n\n'
                'This link expires in 20 minutes and can be used once. '
                'If you did not request it, ignore this email. Your password has not changed.')
        page = frame('Reset your Dhruva password', '<p>Choose a new password using the link below.</p>'
                     f'<p><a href="{html.escape(link, quote=True)}">Reset password</a></p>'
                     '<p>This link expires in 20 minutes and can be used once.</p>'
                     '<p>If you did not request this, ignore this email. Your password has not changed.</p>')
        try:
            problem = send_mail(email, 'Reset your Dhruva password', text, page)
        except Exception:
            problem = UNAVAILABLE
        if problem:
            db = open_db()
            try:
                db.execute('DELETE FROM password_resets WHERE token = ?', (fingerprint(raw),))
                db.commit()
            finally:
                db.close()
            # No address or reset URL in logs, or a different account-existence response.
            print('password_reset_email_failed', flush=True)
    return None


def valid_reset(token):
    if not _token_ok(token):
        return False
    db = open_db()
    try:
        return bool(db.execute("SELECT 1 FROM password_resets r JOIN people p ON p.email = r.email "
                               "AND p.way = 'password' WHERE r.token = ? AND r.ends > ?",
                               (fingerprint(token), time.time())).fetchone())
    finally:
        db.close()


def reset_password(token, password):
    if not _token_ok(token):
        return INVALID
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        return 'Please use 8 to 128 characters in your password.'
    salt = secrets.token_hex(16)
    hashed = scramble(password, salt)
    db = open_db()
    try:
        _lock(db)
        row = db.execute('DELETE FROM password_resets WHERE token = ? AND ends > ? RETURNING email',
                         (fingerprint(token), time.time())).fetchone()
        if not row:
            db.commit()
            return INVALID
        email = row[0]
        changed = db.execute("UPDATE people SET salt = ?, password = ? WHERE email = ? AND way = 'password'",
                             (salt, hashed, email))
        if changed.rowcount != 1:
            db.commit()
            return INVALID
        db.execute('DELETE FROM password_resets WHERE email = ?', (email,))
        db.execute('DELETE FROM sessions WHERE email = ?', (email,))
        db.execute('DELETE FROM tries WHERE email = ?', (email,))
        db.commit()
    finally:
        db.close()
    try:
        problem = send_mail(email, 'Your Dhruva password was changed',
                            'Your Dhruva password was changed. All previous sign-in sessions have ended. '
                            'If this was not you, request a new password reset immediately.',
                            frame('Password changed', '<p>Your password was changed and previous sign-in sessions have ended.</p>'
                                  '<p>If this was not you, request a new password reset immediately.</p>'))
        if problem:
            print('password_reset_notice_failed', flush=True)
    except Exception:
        print('password_reset_notice_failed', flush=True)
    return None
