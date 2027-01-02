"""Persistent daily Auto Apply schedules. The local runner is independent of the browser."""
import fcntl
import json
import os
import subprocess
import sys
import time
from datetime import datetime, time as clock_time, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from db import open_db
from account import load_answers, load_applications, load_profile, save_application
from form_answers import form_link, posting_key
from resume_parts import join_resume

HERE = Path(__file__).resolve().parent
RUNNER = None


def load_schedule(user):
    db = open_db()
    try:
        row = db.execute('SELECT data FROM schedules WHERE "user" = ?', (user,)).fetchone()
        return json.loads(row[0]) if row else {}
    finally:
        db.close()


def save_schedule(user, schedule):
    db = open_db()
    try:
        db.execute('INSERT INTO schedules ("user", data) VALUES (?, ?) ON CONFLICT ("user") DO UPDATE SET data = excluded.data',
                   (user, json.dumps(schedule)))
        db.commit()
    finally:
        db.close()
    if os.getenv("WORKER_WAKE_URL"):
        import sender
        sender.wake_worker()


def runs_for(user):
    db = open_db()
    try:
        return [(day, json.loads(data)) for day, data in db.execute(
            'SELECT day, data FROM schedule_runs WHERE "user" = ? ORDER BY day DESC LIMIT 30', (user,)).fetchall()]
    finally:
        db.close()


def record(user, day, data, claim=False):
    db = open_db()
    try:
        sql = ('INSERT INTO schedule_runs ("user", day, data) VALUES (?, ?, ?) ON CONFLICT DO NOTHING'
               if claim else 'UPDATE schedule_runs SET data = ? WHERE "user" = ? AND day = ?')
        encoded = json.dumps(data)
        cursor = db.execute(sql, (user, day, encoded) if claim else (encoded, user, day))
        changed = cursor.rowcount == 1
        if claim and not changed:
            row = db.execute('SELECT data FROM schedule_runs WHERE "user" = ? AND day = ?', (user, day)).fetchone()
            if row:
                old = json.loads(row[0])
                retryable = old.get("state", "").startswith(("No eligible", "Could not reach", "Stopped"))
                due = time.time() >= old.get("retry_after", 0) or old.get("schedule_id") != data.get("schedule_id")
                if retryable and not old.get("jobs") and not old.get("plan") and due:
                    cursor = db.execute('UPDATE schedule_runs SET data = ? WHERE "user" = ? AND day = ? AND data = ?',
                                        (encoded, user, day, row[0]))
                    changed = cursor.rowcount == 1
        db.commit()
        return changed
    finally:
        db.close()


def window(schedule, now):
    local = now.astimezone(ZoneInfo(schedule["zone"]))
    day = local.date().isoformat()
    if not schedule.get("enabled") or not schedule["first"] <= day <= schedule["last"]:
        return None
    start = datetime.combine(local.date(), clock_time.fromisoformat(schedule["start"]), local.tzinfo)
    end = datetime.combine(local.date(), clock_time.fromisoformat(schedule["end"]), local.tzinfo)
    return (day, end.timestamp()) if start <= local < end else None


def permitted(user, deadline, schedule_id):
    schedule = load_schedule(user)
    return (time.time() < deadline and schedule.get("enabled")
            and schedule.get("id") == schedule_id and bool(schedule.get("authorized"))
            and bool(load_profile(user)))


def matching_jobs(resume, answers, filters, excluded, count, legacy_minimum=None):
    """Rank the same candidate pool for both the preview and the daily worker."""
    import find

    years = answers.get("years") or 0
    level = "new_grad" if years < 1 else "junior" if years < 3 else "mid" if years < 5 else "senior"
    found = find.pick(filters, resume, applied_postings=excluded)
    # Read all candidates so the most recent companies cannot crowd out suitable jobs.
    reviewed = find.judged(found, resume, level, filters)
    eligible, seen = [], set(excluded)
    for result in reviewed:
        job, match = result["job"], result["match"]
        key = posting_key(job)
        if key in seen or result["fit"] not in ("good", "stretch") or not match.get("found_in_resume") or not form_link(job):
            continue
        if result["fit"] == "stretch" and find.level_of(job["title"]) == "Lead and above":
            continue
        if legacy_minimum is not None and match["match_percent"] < legacy_minimum:
            continue
        seen.add(key)
        eligible.append(result)
    return eligible, len(reviewed), len(found)


def run_daily(user, schedule, day, deadline):
    import sender
    from kit import new_kit, number_for

    report = {"state": "Searching", "jobs": [], "target": schedule["count"], "schedule_id": schedule["id"]}
    if not record(user, day, report, claim=True):
        return
    try:
        profile = load_profile(user)
        if not profile or not permitted(user, deadline, schedule["id"]):
            report["state"] = "Paused — check profile and schedule permission"
            return
        resume = join_resume(profile)
        if not resume.strip():
            report["state"] = "Paused — resume missing"
            return
        answers = load_answers(user)
        used = {posting_key(kit) for kit in load_applications(user)}
        results, reviewed, total = matching_jobs(resume, answers, schedule["filters"], used, schedule["count"],
                                                legacy_minimum=schedule.get("minimum"))
        plan = [new_kit(result) for result in results[:schedule["count"]]]
        report.update(state="Waiting for first job" if plan else "No eligible jobs found in the window",
                      reviewed=reviewed, candidates=total, eligible=len(results), plan=plan)
    except Exception as error:
        report["state"] = "Stopped — " + type(error).__name__
    finally:
        if not report["jobs"] and not report.get("plan"):
            report["retry_after"] = time.time() + 600
        record(user, day, report)


def active_serial(user):
    """An application remains active until confirmed sent or explicitly stopped."""
    import sender
    from kit import number_for

    for kit in load_applications(user):
        if kit["status"] != "Ready" or kit.get("serial_waiting"):
            continue
        now = sender.progress(number_for(kit["url"], user), user) or {}
        if sender.hosted():
            # Online, a job that waits for an answer steps aside. Only a form that is open right now counts
            if now.get("state") in ("waiting", "filling", "code"):
                return True
            continue
        # A confirmed employer ban ends this automation attempt; keep its record,
        # but don't make all future jobs wait behind an application we cannot submit.
        if sender.terminal_policy(now):
            continue
        if kit.get("serial_job") or kit.get("scheduled_day"):
            return True
        state = now.get("state")
        if state in ("waiting", "filling", "ask", "check", "code", "document"):
            return True
    return False


def queue_manual(user, kits):
    """Persist a selected batch without starting multiple workers or generating documents early."""
    batch_time = time.time()
    import sender
    from kit import number_for
    problems = []
    for index, kit in enumerate(kits):
        kit.update(serial_waiting=True, serial_job=True, serial_order=batch_time + index / 1000)
        if sender.hosted() and sender.cloud_enabled():
            try:
                if not sender.apply_for(user, kit, number_for(kit["url"], user), documents={}):
                    problems.append(f"{kit['company']}: an application is already recorded.")
            except ValueError:
                problems.append(f"{kit['company']}: this employer form is unsupported. Open the job posting to apply.")
            except Exception:
                problems.append(f"{kit['company']}: could not queue the application. Please retry.")
        else:
            save_application(user, kit)
    start_runner()
    return problems


def advance_manual(user):
    import sender
    from kit import number_for

    if active_serial(user):
        return False
    queued = sorted((kit for kit in load_applications(user)
                     if kit.get("serial_waiting") and kit["status"] == "Ready"),
                    key=lambda kit: kit.get("serial_order", 0))
    if not queued:
        return False
    kit = queued[0]
    number = number_for(kit["url"], user)
    kit["serial_waiting"] = False
    save_application(user, kit)
    try:
        sender.apply_for(user, kit, number, documents={})
    except Exception:
        sender.mark_unsent(number)
    return True


def advance_run(user, schedule, day, deadline):
    import sender
    from kit import number_for

    row = next((run for run_day, run in runs_for(user) if run_day == day), None)
    if not row or "plan" not in row or row.get("schedule_id") != schedule["id"]:
        return
    if not row["plan"]:
        if row["jobs"] and not active_serial(user) and row["state"] != "Daily queue completed":
            row["state"] = "Daily queue completed"
            record(user, day, row)
        return
    if not permitted(user, deadline, schedule["id"]):
        return
    if active_serial(user):
        return
    profile = load_profile(user)
    if not profile:
        return
    resume = join_resume(profile)
    used = {posting_key(kit) for kit in load_applications(user)}
    while row["plan"] and len(row["jobs"]) < row["target"]:
        previous = json.loads(json.dumps(row))
        kit = row["plan"].pop(0)
        if posting_key(kit) in used or sender.progress(number_for(kit["url"], user), user):
            record(user, day, row)
            continue
        number = number_for(kit["url"], user)
        kit.update(resume=resume, read=True, scheduled_day=day, serial_job=True)
        kit["dates"]["Ready"] = day
        row["jobs"].append({"url": kit["url"], "company": kit["company"], "title": kit["title"], "number": number})
        row["state"] = "Applying one at a time"
        if sender.hosted():
            try:
                sender.apply_for(user, kit, number, documents={}, schedule_deadline=deadline,
                                 schedule_id=schedule["id"], scheduled_run=(day, previous, row))
            except ValueError:
                row["jobs"].pop()
                row.setdefault("unsupported", []).append(kit["company"])
                record(user, day, row)
                continue
            except Exception:
                # All writes roll back together; the coordinator can retry the original plan.
                return
        else:
            save_application(user, kit)
            record(user, day, row)
            try:
                sender.apply_for(user, kit, number, documents={}, schedule_deadline=deadline, schedule_id=schedule["id"])
            except Exception:
                sender.mark_unsent(number)
        return
    row["state"] = "Daily queue completed"
    record(user, day, row)



def start_runner():
    global RUNNER
    if os.getenv("K_SERVICE") or os.getenv("DHRUVA_HOSTED") == "1" or sys.platform != "darwin":
        return
    if RUNNER is not None and RUNNER.poll() is None:
        return
    RUNNER = subprocess.Popen([sys.executable, str(HERE / "scheduler.py")],
                              cwd=HERE, start_new_session=True,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    import sender
    from kit import harvest

    sender.HOME.mkdir(parents=True, exist_ok=True)
    with open(sender.HOME / "scheduler.lock", "a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return
        alerts = set()
        while True:
            try:
                db = open_db()
                try:
                    schedules = dict(db.execute('SELECT "user", data FROM schedules').fetchall())
                    users = {row[0] for row in db.execute('SELECT DISTINCT "user" FROM applications').fetchall()} | set(schedules)
                finally:
                    db.close()
                for user in users:
                    # Harvest confirmed submissions before choosing the next job.
                    harvest(user, load_applications(user))
                    schedule = json.loads(schedules[user]) if user in schedules else {}
                    due = window(schedule, datetime.now(timezone.utc)) if schedule else None
                    if due:
                        run_daily(user, schedule, *due)
                        advance_run(user, schedule, *due)
                    advance_manual(user)
                    # One alert at a time. Other pending legacy applications stay visible in Notifications.
                    pending = []
                    for kit in load_applications(user):
                        if kit["status"] != "Ready" or not (kit.get("scheduled_day") or kit.get("serial_job")) or kit.get("serial_waiting"):
                            continue
                        from kit import number_for
                        number = number_for(kit["url"], user)
                        now = sender.progress(number, user) or {}
                        state = now.get("state")
                        if state in (*sender.NEEDS_YOU, "failed", "skip") and not sender.terminal_policy(now):
                            pending.append((kit.get("serial_order", 0), number, state))
                    if pending:
                        _, number, state = min(pending)
                        key = (user, number)
                        if key not in alerts:
                            alerts.add(key)
                            subprocess.Popen(["/usr/bin/afplay", "/System/Library/Sounds/Glass.aiff"],
                                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
            time.sleep(10)


if __name__ == "__main__":
    main()
