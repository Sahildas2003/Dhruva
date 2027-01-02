"""Durable, account-scoped application queue and live-worker commands."""
import json
import time
from uuid import uuid4

from db import already_there, open_db

COMMAND_STATES = {"answer": {"ask"}, "send": {"check"}, "code": {"code"},
                  "restart": {"document", "policy_clear"}, "close": {"ask", "check", "code", "robot", "document", "policy_clear"}}


def enqueue(user, number, url, request=None, application=None, scheduled_run=None):
    if not user or not number or not url:
        raise ValueError("Account, application ID and URL are required")
    db = open_db()
    try:
        now = time.time()
        data = {"state": "waiting", "words": "Queued for worker", "request": request or {}}
        row = db.execute(
            'INSERT INTO cloud_applications ("user", number, url, state, data, created, updated) '
            "VALUES (?, ?, ?, 'queued', ?, ?, ?) ON CONFLICT DO NOTHING",
            (user, number, url, json.dumps(data), now, now),
        )
        if row.rowcount != 1:
            return False
        # The queue, saved application and scheduled report must become visible together.
        if application is not None:
            from account import save_application
            if application["url"] != url:
                raise ValueError("Application URL does not match its queue entry")
            save_application(user, application, connection=db)
        if scheduled_run is not None:
            day, previous, report = scheduled_run
            updated = db.execute('UPDATE schedule_runs SET data = ? WHERE "user" = ? AND day = ? AND data = ?',
                                 (json.dumps(report), user, day, json.dumps(previous)))
            if updated.rowcount != 1:
                return False
        db.commit()
        return True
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
    """The partial unique index arbitrates concurrent claims for the same account."""
    db = open_db()
    now = time.time()
    try:
        row = db.execute(
            """SELECT q."user", q.number, q.url, q.data FROM cloud_applications q
                WHERE q.state = 'queued' AND NOT EXISTS (
                    SELECT 1 FROM cloud_applications a WHERE a."user" = q."user" AND a.state = 'running')
                ORDER BY q.created, q.number LIMIT 1"""
        ).fetchone()
        if not row:
            return None
        user, number, url, raw = row
        token = uuid4().hex
        data = json.loads(raw)
        status = {**data, "state": "filling", "words": "Worker started"}
        cursor = db.execute(
            """UPDATE cloud_applications SET state = 'running', lease_token = ?, lease_until = ?,
               data = ?, updated = ? WHERE "user" = ? AND number = ? AND state = 'queued'""",
            (token, now + lease_seconds, json.dumps(status), now, user, number),
        )
        db.commit()
        return {"user": user, "number": number, "url": url, "lease_token": token,
                "request": data.get("request", {}), "docs": data.get("docs") or {},
                "given": data.get("given") or {}, "approved": data.get("approved")} if cursor.rowcount == 1 else None
    except already_there():
        return None
    finally:
        db.close()


def renew(user, number, token, lease_seconds=120):
    now = time.time()
    db = open_db()
    try:
        cursor = db.execute(
            """UPDATE cloud_applications SET lease_until = ? WHERE "user" = ? AND number = ?
               AND lease_token = ? AND state = 'running' AND lease_until > ?""",
            (now + lease_seconds, user, number, token, now),
        )
        db.commit()
        return cursor.rowcount == 1
    finally:
        db.close()


def update(user, number, token, data):
    """Persist an intermediate state while the worker owns the live browser."""
    now = time.time()
    db = open_db()
    try:
        cursor = db.execute(
            """UPDATE cloud_applications SET data = ?, updated = ? WHERE "user" = ? AND number = ?
               AND state = 'running' AND lease_token = ? AND lease_until > ?""",
            (json.dumps(data), now, user, number, token, now),
        )
        db.commit()
        return cursor.rowcount == 1
    finally:
        db.close()


def request_action(user, number, action, payload=None):
    """Accept one owner-authenticated command for the currently displayed form state."""
    if not user or action not in COMMAND_STATES:
        raise ValueError("Account and valid application action required")
    payload = payload or {}
    if not isinstance(payload, dict) or len(json.dumps(payload).encode()) > 200_000:
        return False
    if action == "code" and (not isinstance(payload.get("code"), str) or not 1 <= len(payload["code"].strip()) <= 12):
        return False
    db = open_db()
    try:
        row = db.execute('SELECT data, lease_until, state FROM cloud_applications WHERE "user" = ? AND number = ?', (user, number)).fetchone()
        if not row or row[2] not in ("running", "needs_input"):
            return False
        raw, expiry, place = row
        now = time.time()
        data = json.loads(raw)
        if place == "needs_input":
            return _resume(db, user, number, action, payload, data, raw, now)
        if expiry <= now or data.get("state") not in COMMAND_STATES[action]:
            return False
        # Compare the exact displayed state, then record the command atomically.
        cursor = db.execute(
            """UPDATE cloud_applications SET data = ?, updated = ? WHERE "user" = ? AND number = ?
               AND state = 'running' AND lease_until > ? AND data = ?""",
            (json.dumps({**data, "state": "filling", "words": "Continuing application"}), now, user, number, now, raw),
        )
        if cursor.rowcount != 1:
            return False
        db.execute('INSERT INTO cloud_commands ("user", number, data) VALUES (?, ?, ?)',
                   (user, number, json.dumps({"action": action, "payload": payload or {}})))
        db.commit()
        return True
    except already_there():
        return False
    finally:
        db.close()


def _resume(db, user, number, action, payload, data, raw, now):
    """The form was closed while it waited for the person. Put it back in line with their answers."""
    if data.get("state") not in COMMAND_STATES[action] or action == "code":
        return False
    if action == "close":
        state, fresh = "stopped", {"state": "skip", "words": "Stopped by applicant"}
    else:
        state = "queued"
        given = {**(data.get("given") or {}), **payload.get("changes", {})}
        fresh = {"state": "waiting", "words": "Continuing with your answers", "request": {"auto": True},
                 "docs": payload.get("documents") if action == "restart" else data.get("docs") or {}, "given": given}
        if action == "send":
            # Send only if the form is filled in again exactly as the person read it
            seen = {line["label"]: line["value"] for line in data.get("filled", [])}
            for line in data.get("filled", []):
                if line.get("from") == "draft" and line["label"] not in given:
                    given[line["label"]] = [one for one in line.get("options") or [] if one in line["value"]] if line.get("many") else line["value"]
            for label, value in payload.get("changes", {}).items():
                seen[label] = ", ".join(value) if isinstance(value, list) else value
            fresh["approved"] = seen
    cursor = db.execute(
        """UPDATE cloud_applications SET state = ?, data = ?, updated = ?
           WHERE "user" = ? AND number = ? AND state = 'needs_input' AND data = ?""",
        (state, json.dumps(fresh), now, user, number, raw),
    )
    db.commit()
    return cursor.rowcount == 1


def take_command(user, number, token):
    """Consume a command exactly once; email codes are deleted from the queue immediately."""
    now = time.time()
    db = open_db()
    try:
        cursor = db.execute(
            """UPDATE cloud_applications SET updated = ? WHERE "user" = ? AND number = ?
               AND state = 'running' AND lease_token = ? AND lease_until > ?""",
            (now, user, number, token, now),
        )
        if cursor.rowcount != 1:
            return None
        row = db.execute('SELECT data FROM cloud_commands WHERE "user" = ? AND number = ?', (user, number)).fetchone()
        if row:
            db.execute('DELETE FROM cloud_commands WHERE "user" = ? AND number = ?', (user, number))
        db.commit()
        return json.loads(row[0]) if row else None
    finally:
        db.close()


def finish(user, number, token, state, data):
    if state not in ("needs_input", "needs_review", "sent", "stopped", "failed"):
        raise ValueError("Invalid worker outcome")
    if state == "failed":
        state = "needs_review"
    ui_state = {"needs_input": "ask", "needs_review": "unsure", "sent": "sent", "stopped": "skip"}[state]
    updated = time.time()
    if state == "needs_input" or data.get("state") == "robot":
        ui_state = data["state"]        # keep saying what is needed: an answer, a look, a document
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
        if cursor.rowcount:
            db.execute('DELETE FROM cloud_commands WHERE "user" = ? AND number = ?', (user, number))
        db.commit()
        return cursor.rowcount == 1
    finally:
        db.close()


def stop(user, number):
    """Queued or paused attempts may be stopped without affecting another account."""
    db = open_db()
    try:
        cursor = db.execute(
            """UPDATE cloud_applications SET state = 'stopped', data = ?, updated = ?, lease_token = NULL, lease_until = NULL
               WHERE "user" = ? AND number = ? AND state IN ('queued','needs_input','needs_review')""",
            (json.dumps({"state": "skip", "words": "Stopped by applicant"}), time.time(), user, number),
        )
        if cursor.rowcount:
            db.execute('DELETE FROM cloud_commands WHERE "user" = ? AND number = ?', (user, number))
        db.commit()
        return cursor.rowcount == 1
    finally:
        db.close()


def retry_review(user, number, documents=None):
    """Explicit retry after the applicant confirms there was no submission."""
    db = open_db()
    try:
        row = db.execute('SELECT data FROM cloud_applications WHERE "user" = ? AND number = ? AND state = ?',
                         (user, number, "needs_review")).fetchone()
        if not row:
            return False
        data = json.loads(row[0])
        status = {"state": "waiting", "words": "Applicant approved restarting the form",
                  "request": {"auto": True, "manual_retry": True}, "given": data.get("given") or {}, "docs": documents if documents is not None else data.get("docs") or {}}
        cursor = db.execute(
            """UPDATE cloud_applications SET state = 'queued', data = ?, updated = ?
               WHERE "user" = ? AND number = ? AND state = 'needs_review' AND data = ?""",
            (json.dumps(status), time.time(), user, number, row[0]),
        )
        db.commit()
        return cursor.rowcount == 1
    finally:
        db.close()


def expire_leases():
    """Preserve saved documents and questions; never automatically repeat a possibly sent form."""
    now = time.time()
    db = open_db()
    try:
        rows = db.execute("""SELECT "user", number, data FROM cloud_applications
                           WHERE state = 'running' AND lease_until <= ?""", (now,)).fetchall()
        expired = 0
        for user, number, raw in rows:
            status = {**json.loads(raw), "state": "unsure",
                      "words": "Worker lost connection. Check for employer confirmation before retrying."}
            cursor = db.execute(
                """UPDATE cloud_applications SET state = 'needs_review', data = ?, updated = ?,
                   lease_token = NULL, lease_until = NULL
                   WHERE "user" = ? AND number = ? AND state = 'running' AND lease_until <= ?""",
                (json.dumps(status), now, user, number, now),
            )
            if cursor.rowcount:
                db.execute('DELETE FROM cloud_commands WHERE "user" = ? AND number = ?', (user, number))
                expired += 1
        db.commit()
        return expired
    finally:
        db.close()
