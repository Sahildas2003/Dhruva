"""Durable, account-scoped workflow records for the future hosted form worker.

Only authenticated application code should supply the account identifier.
A timed-out worker is moved to review, never automatically submitted again.
"""
import json
import time
from uuid import uuid4

from db import already_there, open_db

ACTIVE = ("running", "needs_input", "needs_review")


def enqueue(user, number, url):
    if not user or not number or not url:
        raise ValueError("Account, application ID and URL are required")
    db = open_db()
    try:
        row = db.execute(
            'INSERT INTO cloud_applications ("user", number, url, state, data, created, updated) '
            "VALUES (?, ?, ?, 'queued', ?, ?, ?) ON CONFLICT DO NOTHING",
            (user, number, url, json.dumps({"state": "waiting", "words": "Queued for worker"}), time.time(), time.time()),
        )
        db.commit()
        return row.rowcount == 1
    finally:
        db.close()


def progress(user, number):
    if not user:
        raise ValueError("Account required")
    db = open_db()
    try:
        row = db.execute('SELECT data FROM cloud_applications WHERE "user" = ? AND number = ?',
                         (user, number)).fetchone()
        return json.loads(row[0]) if row else None
    finally:
        db.close()


def claim(lease_seconds=120):
    """One application per account. The partial unique index arbitrates concurrent claims."""
    db = open_db()
    now = time.time()
    try:
        row = db.execute(
            """SELECT q."user", q.number, q.url FROM cloud_applications q
                WHERE q.state = 'queued' AND NOT EXISTS (
                    SELECT 1 FROM cloud_applications a WHERE a."user" = q."user"
                      AND a.state IN ('running','needs_input','needs_review'))
                ORDER BY q.created, q.number LIMIT 1"""
        ).fetchone()
        if not row:
            return None
        user, number, url = row
        token = uuid4().hex
        cursor = db.execute(
            """UPDATE cloud_applications SET state = 'running', lease_token = ?, lease_until = ?,
               data = ?, updated = ? WHERE "user" = ? AND number = ? AND state = 'queued'""",
            (token, now + lease_seconds, json.dumps({"state": "filling", "words": "Worker started"}), now, user, number),
        )
        db.commit()
        return {"user": user, "number": number, "url": url, "lease_token": token} if cursor.rowcount == 1 else None
    except already_there():
        return None
    finally:
        db.close()


def finish(user, number, token, state, data):
    """Only the current, unexpired lease holder may write an outcome."""
    if state not in ("needs_input", "needs_review", "sent", "stopped", "failed"):
        raise ValueError("Invalid worker outcome")
    # A failed attempt must be reviewed before another application is started.
    if state == "failed":
        state = "needs_review"
    ui_state = {"needs_input": "ask", "needs_review": "unsure", "sent": "sent", "stopped": "skip"}[state]
    updated = time.time()
    status = {**data, "state": ui_state}
    if state == "needs_review":
        status.setdefault("words", "Check whether the employer received this application before retrying.")
    db = open_db()
    try:
        cursor = db.execute(
            """UPDATE cloud_applications SET state = ?, data = ?, updated = ?, lease_token = NULL, lease_until = NULL
               WHERE "user" = ? AND number = ? AND state = 'running' AND lease_token = ? AND lease_until > ?""",
            (state, json.dumps(status), updated, user, number, token, updated),
        )
        db.commit()
        return cursor.rowcount == 1
    finally:
        db.close()


def expire_leases():
    """A crashed worker may have submitted the form. Never blindly repeat it."""
    now = time.time()
    db = open_db()
    try:
        cursor = db.execute(
            """UPDATE cloud_applications SET state = 'needs_review', data = ?, updated = ?,
               lease_token = NULL, lease_until = NULL
               WHERE state = 'running' AND lease_until <= ?""",
            (json.dumps({"state": "unsure", "words": "Worker lost connection. Check for employer confirmation before retrying."}), now, now),
        )
        db.commit()
        return cursor.rowcount
    finally:
        db.close()
