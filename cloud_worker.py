"""Hosted application worker. One isolated browser and temporary directory per claim.

Deploy as a private background process, with a separate restricted service identity.
The web service must explicitly enable the hosted worker to accept work.
"""
import json
import os
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

import cloud_queue
import form_filler
import sender
from account import load_applications, load_profile, load_answers, save_application
from kit import number_for, mark_applied
from form_answers import simple
from resume_parts import join_resume


ATS_HOSTS = frozenset({"job-boards.greenhouse.io", "boards.greenhouse.io", "jobs.lever.co",
                       "jobs.eu.lever.co", "jobs.ashbyhq.com"})
# How long an open form waits for the person, in seconds. Only an email code needs the same open page
PATIENCE = {"code": 240}
SHORT_WAIT = 30
NEW_JOBS_UNTIL = 330        # the container may live 12 minutes, so the last job always has time to finish

ASSET_HOSTS = frozenset({"cdn.jsdelivr.net", "cdnjs.cloudflare.com", "fonts.googleapis.com", "fonts.gstatic.com",
                         "www.google.com", "www.gstatic.com", "js.stripe.com", "assets.greenhouse.io",
                         "app.greenhouse.io", "boards-api.greenhouse.io", "cdn.ashbyhq.com",
                         "api.ashbyhq.com", "api.lever.co", "jobs.lever.co"})


def trusted_url(url, navigation=True):
    try:
        value = urlsplit(url)
        return (value.scheme == "https" and value.username is None and value.password is None
                and value.port in (None, 443) and value.hostname in (ATS_HOSTS if navigation else ATS_HOSTS | ASSET_HOSTS))
    except (ValueError, TypeError):
        return False


def restricted_route(route):
    request = route.request
    if trusted_url(request.url, request.is_navigation_request()):
        route.continue_()
    else:
        route.abort()


def launch_browser(play):
    # Browser processes should not inherit the database or Gemini credentials.
    external_env = {key: value for key, value in os.environ.items()
                    if key in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "DISPLAY")}
    external_env.setdefault("HOME", str(Path.home()))
    return play.chromium.launch(headless=True, env=external_env,
                                args=["--force-webrtc-ip-handling-policy=disable_non_proxied_udp"])


def validate_page(page):
    if not trusted_url(page.url):
        raise RuntimeError("The form redirected outside the supported employer boards.")


def load_kit(user, number, url):
    for kit in load_applications(user):
        if kit["url"] == url and number_for(url, user) == number and kit["status"] == "Ready":
            return kit
    raise RuntimeError("Application no longer belongs to an active account queue.")


def prepare_task(claim, folder, docs=None):
    user, number, url = claim["user"], claim["number"], claim["url"]
    kit = load_kit(user, number, url)
    profile = load_profile(user)
    if not profile:
        raise RuntimeError("The applicant profile is missing.")
    form = sender.form_of(kit)
    if not form or not trusted_url(form):
        raise RuntimeError("This employer form is not supported in the hosted worker.")
    facts = sender.facts_for(user, kit)
    facts["resume_text"] = join_resume(profile)
    facts["own"] = {**facts.get("own", {}), **{simple(label): value for label, value in (claim.get("given") or {}).items()}}
    if not facts["resume_text"].strip():
        raise RuntimeError("The applicant resume is missing.")
    kit["serial_waiting"] = False
    save_application(user, kit)
    request = claim.get("request", {})
    auto = bool(request.get("auto") and load_answers(user).get("send_without_review"))
    if request.get("schedule_id"):
        from scheduler import permitted
        auto = permitted(user, request.get("schedule_deadline", 0), request["schedule_id"])
    task = {"number": number, "user": user, "form": form, "place": kit.get("place") or "",
            "facts": facts, "resume": str(Path(folder) / "Resume.docx"), "letter": None,
            "show": False, "auto": auto, "agree": auto and sender.may_agree(user), "send": auto and os.getenv("DHRUVA_CLOUD_ALLOW_SUBMIT") == "1",
            "docs": docs if docs is not None else claim.get("docs") or {},
            "job": {key: kit.get(key, "") for key in ("title", "company", "place", "description", "url")}}
    if request.get("schedule_id"):
        task.update(schedule_deadline=request.get("schedule_deadline"), schedule_id=request["schedule_id"])
    return task


def run_claim(claim, browser, idle_seconds=None, configure_context=None):
    """Own a single job until sent, stopped, or a human-review state is required."""
    user, number, token = claim["user"], claim["number"], claim["lease_token"]
    lease_alive = threading.Event()
    lease_alive.set()
    stopped = threading.Event()
    status = {"state": "filling", "words": "Preparing application"}
    last_task = None

    def heartbeat():
        while not stopped.wait(25):
            try:
                if not cloud_queue.renew(user, number, token):
                    lease_alive.clear()
                    return
            except Exception:
                lease_alive.clear()
                return

    def guard():
        if not lease_alive.is_set() or not cloud_queue.renew(user, number, token):
            raise RuntimeError("Worker lease is no longer valid.")

    def before_submit(page, task):
        guard()
        validate_page(page)
        load_kit(user, number, claim["url"])
        _, blocked = form_filler.application_rules(page)
        if blocked:
            raise RuntimeError("Employer restrictions prevent hosted submission.")
        if os.getenv("DHRUVA_CLOUD_ALLOW_SUBMIT") != "1":
            raise RuntimeError("Hosted submission is disabled.")
        if not task.get("manual_approval") and not task.get("schedule_id") and not sender.is_auto(user):
            raise RuntimeError("Automatic sending permission was withdrawn.")

    def sink(state, words, questions, task):
        # No raw form content or applicant details are written to service logs.
        status.update(state=state, words=words, questions=questions, filled=task.get("filled", []),
                      docs=task.get("docs") or {}, request=claim.get("request", {}))
        if not cloud_queue.update(user, number, token, status):
            lease_alive.clear()
            raise RuntimeError("Lost cloud application lease.")

    heartbeat_thread = threading.Thread(target=heartbeat, daemon=True)
    heartbeat_thread.start()
    outcome = "needs_review"
    try:
        with tempfile.TemporaryDirectory(prefix="dhruva-job-") as folder:
            context = browser.new_context(accept_downloads=False, service_workers="block")
            context.route("**/*", restricted_route)
            context.route_web_socket("**/*", lambda socket: socket.close())
            if configure_context:
                configure_context(context)
            try:
                task = prepare_task(claim, folder)
                last_task = task
                task.update(status_sink=sink, before_submit=before_submit, validate_page=validate_page)
                guard()
                try:
                    form_filler.make_documents(task)
                    page = form_filler.do_task(context, task)
                except form_filler.DocumentNeedsReview as error:
                    form_filler.show_document_issue(task, error)
                    page = None
                # The person already read and approved this exact form
                approved = claim.get("approved")
                if page and approved and status["state"] == "check" and {line["label"]: line["value"] for line in task["filled"]} == approved:
                    task["manual_approval"] = True
                    form_filler.send(page, task)
                waiting_since, waiting_for = time.monotonic(), status["state"]
                while lease_alive.is_set():
                    state = status["state"]
                    if state != waiting_for:
                        waiting_since, waiting_for = time.monotonic(), state
                    if state == "sent":
                        outcome = "sent"
                        break
                    if state == "skip":
                        outcome = "stopped"
                        break
                    if state in ("failed", "unsure", "robot", "window"):
                        outcome = "needs_review"
                        break
                    if time.monotonic() - waiting_since >= (PATIENCE.get(state, SHORT_WAIT) if idle_seconds is None else idle_seconds):
                        if state == "code":
                            status["words"] = "The code was not entered in time, so the company did not accept the form yet. Continue to get a new code."
                            outcome = "needs_review"
                        else:
                            outcome = "needs_input"        # the next job can go on, this one waits for the person
                        break
                    command = cloud_queue.take_command(user, number, token)
                    if not command:
                        stopped.wait(1)
                        continue
                    waiting_since = time.monotonic()
                    action, payload = command["action"], command["payload"]
                    if action == "close":
                        status["words"] = "Stopped by applicant."
                        outcome = "stopped"
                        break
                    guard()
                    if action == "restart":
                        if page:
                            page.close()
                        task = prepare_task(claim, folder, payload.get("documents", {}))
                        last_task = task
                        task.update(status_sink=sink, before_submit=before_submit, validate_page=validate_page)
                        try:
                            form_filler.make_documents(task)
                            page = form_filler.do_task(context, task)
                        except form_filler.DocumentNeedsReview as error:
                            form_filler.show_document_issue(task, error)
                            page = None
                        continue
                    if page is None or page.is_closed():
                        raise RuntimeError("The employer form is no longer open.")
                    validate_page(page)
                    if action == "answer":
                        wrong = form_filler.change(page, task, dict(payload.get("changes", {})))
                        if wrong:
                            form_filler.tell(task, "ask", "Some answers need correction.", wrong)
                        else:
                            form_filler.finish(page, task)
                    elif action == "send":
                        wrong = form_filler.change(page, task, dict(payload.get("changes", {})))
                        if wrong:
                            form_filler.tell(task, "ask", "Some answers need correction.", wrong)
                        else:
                            task["manual_approval"] = True
                            task.pop("schedule_deadline", None)
                            task.pop("schedule_id", None)
                            form_filler.send(page, task)
                    elif action == "code":
                        task["manual_approval"] = True
                        task.pop("schedule_deadline", None)
                        task.pop("schedule_id", None)
                        form_filler.type_code(page, task, payload.get("code", ""))
            finally:
                context.close()
    except Exception as error:
        print("Hosted application stopped:", type(error).__name__, flush=True)
        status["words"] = "Cloud worker could not complete this form. Check for employer confirmation before retrying."
    finally:
        stopped.set()
        heartbeat_thread.join(timeout=2)
        if cloud_queue.finish(user, number, token, outcome, status) and outcome == "sent" and last_task:
            kit = next((kit for kit in load_applications(user) if kit["url"] == claim["url"]), None)
            if kit is not None:
                kit.update({key: value for key, value in (status.get("docs") or {}).items() if value})
                kit["proof"] = True
                if kit["status"] in ("Ready", "Saved"):
                    mark_applied(user, kit, status.get("filled"))
            try:
                from mailer import tell_applied
                tell_applied(user, last_task["job"])
            except Exception:
                pass


def worker_slot():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as play:
        while True:
            try:
                if not sender.cloud_enabled():
                    time.sleep(2)
                    continue
                claim = cloud_queue.claim()
                if not claim:
                    time.sleep(2)
                    continue
                # A fresh browser process as well as a fresh context for each application.
                browser = launch_browser(play)
                try:
                    run_claim(claim, browser)
                finally:
                    browser.close()
            except Exception as error:
                print("Cloud worker loop:", type(error).__name__, flush=True)
                time.sleep(5)


def schedule_tick():
    """Only one coordinator across worker replicas may advance daily plans."""
    from datetime import datetime, timezone
    from db import open_db
    from kit import harvest
    import scheduler

    db = open_db()
    try:
        # Postgres transaction-scoped lock is released even when the coordinator crashes.
        if not db.execute("SELECT pg_try_advisory_xact_lock(?)", (241230608,)).fetchone()[0]:
            return
        schedules = db.execute('SELECT "user", data FROM schedules').fetchall()
        for user, raw in schedules:
            if not sender.cloud_enabled():
                return
            schedule = json.loads(raw)
            harvest(user, load_applications(user))
            due = scheduler.window(schedule, datetime.now(timezone.utc))
            if due:
                scheduler.run_daily(user, schedule, *due)
                scheduler.advance_run(user, schedule, *due)
    finally:
        db.close()


def coordinator():
    while True:
        try:
            if sender.cloud_enabled():
                schedule_tick()
        except Exception as error:
            print("Cloud schedule coordinator:", type(error).__name__, flush=True)
        time.sleep(20)


def next_wake(now=None):
    """Return the next useful UTC timestamp, or None if there is no pending work."""
    from datetime import datetime, timedelta, timezone, time as clock_time
    from zoneinfo import ZoneInfo
    from db import open_db
    import scheduler

    now = now or datetime.now(timezone.utc)
    timestamp = now.timestamp()
    candidates = []
    db = open_db()
    try:
        available = db.execute(
            """SELECT 1 FROM cloud_applications q WHERE q.state = 'queued'
               AND NOT EXISTS (SELECT 1 FROM cloud_applications a WHERE a."user" = q."user"
               AND a.state = 'running') LIMIT 1"""
        ).fetchone()
        if available:
            candidates.append(timestamp + 1)
        lease = db.execute("SELECT MIN(lease_until) FROM cloud_applications WHERE state = 'running'").fetchone()[0]
        if lease is not None:
            candidates.append(max(timestamp + 1, lease + 1))
        schedules = db.execute('SELECT "user", data FROM schedules').fetchall()
        for user, raw in schedules:
            try:
                schedule = json.loads(raw)
                if not schedule.get("enabled") or not schedule.get("authorized"):
                    continue
                local = now.astimezone(ZoneInfo(schedule["zone"]))
                first = datetime.fromisoformat(schedule["first"]).date()
                last = datetime.fromisoformat(schedule["last"]).date()
                start = clock_time.fromisoformat(schedule["start"])
                end = clock_time.fromisoformat(schedule["end"])
                day = max(first, local.date())
                if day > last:
                    continue
                if day == local.date() and start <= local.time() < end:
                    report = db.execute('SELECT data FROM schedule_runs WHERE "user" = ? AND day = ?',
                                        (user, day.isoformat())).fetchone()
                    report = json.loads(report[0]) if report else {}
                    # A paused application will wake the worker when the applicant resolves it.
                    if not scheduler.active_serial(user):
                        if report.get("plan"):
                            candidates.append(timestamp + 1)
                        elif not report.get("jobs") and (not report or report.get("state", "").startswith(("No eligible", "Could not reach", "Stopped"))):
                            retry = max(timestamp + 30, report.get("retry_after", 0))
                            if retry < datetime.combine(day, end, local.tzinfo).timestamp():
                                candidates.append(retry)
                    day += timedelta(days=1)
                elif day == local.date() and local.time() >= end:
                    day += timedelta(days=1)
                if day <= last:
                    candidates.append(max(timestamp + 1, datetime.combine(day, start, local.tzinfo).timestamp()))
            except (ValueError, KeyError, TypeError):
                print("Invalid stored schedule ignored", flush=True)
    finally:
        db.close()
    return min(candidates, default=None)


def run_once():
    """Work through the line for some minutes, then report the next wake. Starting a container takes time, so one start does many jobs."""
    from playwright.sync_api import sync_playwright
    if not sender.cloud_enabled():
        raise RuntimeError("Hosted browser worker is not enabled.")
    cloud_queue.expire_leases()
    schedule_tick()
    until = time.monotonic() + NEW_JOBS_UNTIL
    while time.monotonic() < until:
        claim = cloud_queue.claim()
        if not claim:
            break
        with sync_playwright() as play:
            browser = launch_browser(play)
            try:
                run_claim(claim, browser)
            finally:
                browser.close()
        schedule_tick()
    print(json.dumps({"next_wake": next_wake()}), flush=True)


def main():
    if os.getenv("DHRUVA_HOSTED") != "1" or os.getenv("DHRUVA_CLOUD_WORKER_ENABLED") != "1":
        raise RuntimeError("Hosted worker must be explicitly enabled.")
    from db import secret
    if not secret("DATABASE_URL"):
        raise RuntimeError("Hosted worker requires PostgreSQL.")
    count = min(4, max(1, int(os.getenv("DHRUVA_WORKER_SLOTS", "2"))))
    threading.Thread(target=coordinator, daemon=True).start()
    with ThreadPoolExecutor(max_workers=count) as pool:
        slots = [pool.submit(worker_slot) for _ in range(count)]
        last_heartbeat = 0
        while True:
            if any(slot.done() for slot in slots):
                print(json.dumps({"severity": "ERROR", "event": "worker_slot_stopped"}), flush=True)
                # Restart the process so the hosting supervisor can replace a failed slot.
                os._exit(1)
            expired = cloud_queue.expire_leases()
            if expired:
                print(json.dumps({"severity": "WARNING", "event": "worker_leases_expired", "count": expired}), flush=True)
            if time.monotonic() - last_heartbeat >= 60:
                print(json.dumps({"severity": "INFO", "event": "worker_heartbeat", "slots": count,
                                  "submission_enabled": sender.cloud_enabled()}), flush=True)
                last_heartbeat = time.monotonic()
            time.sleep(15)


if __name__ == "__main__":
    import sys
    if "--once" in sys.argv:
        run_once()
    else:
        main()
