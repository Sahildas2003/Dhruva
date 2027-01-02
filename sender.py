"""Connects Dhruva's buttons to form_filler.py, the small helper that fills in company forms on your own computer."""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
import streamlit as st
from account import current_user, load_answers, load_applications, load_profile, on_my_computer, save_answers, save_application
from docx_export import resume_to_docx_bytes
from resume_parts import join_resume
from form_answers import form_link, length_problem, no_ai_rule, simple
from form_filler import ALIVE, HOME, QUEUE, STATUS, VERSION
from job_index import open_jobs

FILES = HOME / "files"
SAYS = {"waiting": "In line", "filling": "Working on it", "ask": "Needs your answer", "document": "Needs document review", "check": "Ready to send", "code": "Needs a code", "robot": "Needs you", "window": "Open in Chrome", "unsure": "Please check", "failed": "Did not go", "skip": "Application paused", "policy_clear": "Rules checked", "sent": "Sent"}
NEEDS_YOU = ("policy_clear", "document", "ask", "check", "code", "robot", "window", "unsure")


def hosted():
    return bool(os.getenv("K_SERVICE") or os.getenv("DHRUVA_HOSTED") == "1")


def cloud_enabled():
    return hosted() and os.getenv("DHRUVA_CLOUD_WORKER_ENABLED") == "1" and os.getenv("DHRUVA_CLOUD_ALLOW_SUBMIT") == "1"


def wake_worker():
    """Notify the hosted scheduler after a durable queue or schedule change."""
    url, token = os.getenv("WORKER_WAKE_URL"), os.getenv("WORKER_WAKE_TOKEN")
    if not cloud_enabled() or not url or not token:
        return False
    import requests
    try:
        result = requests.post(url, headers={"Authorization": f"Bearer {token}"},
                               timeout=5, allow_redirects=False)
        return result.status_code == 202
    except requests.RequestException:
        return False


def why_not():
    if hosted():
        return None if cloud_enabled() else "public"
    # "public" = not on the person's own computer, "setup" = one piece is missing, None = ready
    if not on_my_computer():
        return "public"
    return "setup" if importlib.util.find_spec("playwright") is None else None


def setup_box():
    # Says what is missing, and puts it right with one click
    reason = why_not()
    if reason == "public":
        st.info("Auto Apply is currently unavailable on this instance. You can prepare tailored documents and open the company's application form.")
    elif reason == "setup":
        with st.container(border=True):
            st.markdown("**Auto Apply needs one more piece.** It's a free tool called Playwright, which lets Dhruva fill in forms in Chrome. It takes about a minute.")
            if st.button("Turn on Auto Apply", type="primary", key="setup_go"):
                with st.spinner("Installing. Please keep this page open."):
                    # sys.executable is the same Python that runs Dhruva, so it can't land in the wrong place
                    try:
                        done = subprocess.run([sys.executable, "-m", "pip", "install", "playwright"], capture_output=True, text=True, timeout=300)
                        failed = done.stderr[-300:] if done.returncode else None
                    except subprocess.TimeoutExpired:
                        failed = "It took too long."
                importlib.invalidate_caches()
                if failed or why_not():
                    st.error(f"That didn't work. Please check your internet and try again. {failed or ''}")
                else:
                    st.rerun()


def form_of(kit):
    return kit.get("form") or form_link({"url": kit["url"]})


def find_form(kit):
    # Older jobs were saved without their form. Look the job up again in the list of open jobs
    if form_of(kit):
        return form_of(kit)
    for _, jobs, _ in open_jobs():
        for job in jobs or []:
            if job["url"] == kit["url"]:
                return form_link(job)
    return None


def facts_for(user, kit):
    # Everything the person told us, in one place. Answers for this company win over answers for every company
    answers, profile = load_answers(user), load_profile(user) or {}
    facts = {key: value for key, value in answers.items() if key != "own"}
    facts.update({key: profile[key] for key in ("name", "email", "phone", "location", "linkedin", "github", "website") if profile.get(key)})
    facts["own"] = {**answers.get("own", {}), **kit.get("own", {})}
    facts.update(company=kit["company"], resume_text=join_resume(profile) if profile else kit["resume"])
    return facts


def private_write(path, data):
    # Only this Mac user can read these files
    path.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)
    # First a draft, then one quick swap: nobody can ever read a half-written file
    draft = path.with_name(path.name + ".part")
    draft.write_bytes(data)
    os.chmod(draft, 0o600)
    draft.replace(path)


STARTED = {}        # the helper that this Dhruva started


def helper_alive():
    try:
        number, *version = ALIVE.read_text().split()
        if version != [VERSION]:
            os.kill(int(number), signal.SIGTERM)        # an old helper from before an update
            ALIVE.unlink(missing_ok=True)
            return False
        mine = STARTED.get("helper")
        if mine and mine.pid == int(number):
            return mine.poll() is None
        os.kill(int(number), 0)
        return True
    except (OSError, ValueError):
        return False


def start_helper():
    if helper_alive():
        return
    HOME.mkdir(parents=True, exist_ok=True)
    with open(HOME / "helper.log", "w") as log:
        STARTED["helper"] = subprocess.Popen([sys.executable, str(Path(__file__).with_name("form_filler.py"))], stdout=log, stderr=log, start_new_session=True)
    # Written at once, so ten jobs in one second don't start ten helpers
    ALIVE.write_text(f"{STARTED['helper'].pid} {VERSION}")


def put_in_line(number, task):
    if os.getenv("K_SERVICE") or os.getenv("DHRUVA_HOSTED") == "1":
        raise RuntimeError("The hosted form worker is not enabled.")
    draft = QUEUE / f"{number}.new"
    private_write(draft, json.dumps(task).encode())
    draft.replace(QUEUE / f"{number}.json")
    start_helper()


def tell_helper(number, do, **more):
    # "send" = the person looked at it and said yes, "answer" = new answers for the open form, "code" = the code from their email, "close" = stop
    if hosted():
        if not cloud_enabled():
            return False
        from cloud_queue import request_action
        # Only send the inputs for this exact action, not a local task payload.
        payload = {key: more[key] for key in ("changes", "code") if key in more}
        changed = request_action(current_user(), number, do, payload)
        if changed:
            wake_worker()
        return changed
    now = progress(number) or {}
    private_write(STATUS / f"{number}.json", json.dumps({"v": VERSION, "state": "filling", "words": "Sending" if do != "answer" else "Writing your answers", "questions": [], "filled": now.get("filled", []), "docs": now.get("docs")}).encode())
    put_in_line(number, {"number": number, "do": do, **more})


def is_auto(user):
    # The person gave Dhruva permission, once, to finish and send applications without showing them first
    return bool(load_answers(user).get("send_without_review"))


def may_agree(user):
    # A separate yes: tick plain privacy and "my information is true" boxes without showing them first
    return bool(load_answers(user).get("agree_for_me"))


def make_task(user, kit, number, show=False, documents=None):
    auto = is_auto(user) or bool(kit.get("scheduled_day"))
    facts = facts_for(user, kit)
    person = re.sub(r"[^A-Za-z]+", "_", facts.get("name", "")).strip("_") or "My"
    folder = FILES / number
    resume = folder / f"{person}_Resume.docx"
    if documents is None:
        previous = progress(number) or {}
        documents = previous.get("docs") or {}
    private_write(resume, resume_to_docx_bytes(documents.get("resume") or kit["resume"]))
    return {"number": number, "form": form_of(kit), "place": kit["place"], "facts": facts, "resume": str(resume), "letter": None,
            "auto": auto, "agree": auto and may_agree(user), "docs": documents, "send": auto, "show": show, "user": user,
            "job": {"title": kit["title"], "company": kit["company"], "place": kit["place"], "description": kit["description"], "url": kit["url"]}}


def apply_for(user, kit, number, show=False, documents=None, schedule_deadline=None, schedule_id=None, scheduled_run=None):
    # Puts one job in the helper's line
    if hosted():
        if not cloud_enabled():
            raise RuntimeError("The hosted form worker is not enabled.")
        import cloud_queue
        from cloud_worker import trusted_url
        if not form_of(kit) or not trusted_url(form_of(kit)):
            raise ValueError("Unsupported hosted employer form")
        existing = cloud_queue.progress(user, number)
        if existing:
            if existing.get("state") in ("document", "policy_clear"):
                changed = cloud_queue.request_action(user, number, "restart", {"documents": documents or {}})
                if changed:
                    wake_worker()
                return changed
            if existing.get("state") == "unsure":
                changed = cloud_queue.retry_review(user, number, documents)
                if changed:
                    wake_worker()
                return changed
            return False
        request = {"auto": is_auto(user)}
        if schedule_deadline is not None:
            request.update(schedule_deadline=schedule_deadline, schedule_id=schedule_id, auto=True)
        changed = cloud_queue.enqueue(user, number, kit["url"], request, application=kit, scheduled_run=scheduled_run)
        if changed:
            wake_worker()
        return changed
    task = make_task(user, kit, number, show, documents)
    if schedule_deadline is not None:
        task.update(schedule_deadline=schedule_deadline, schedule_id=schedule_id, auto=True, send=True)
    private_write(STATUS / f"{number}.json", json.dumps({"v": VERSION, "state": "waiting", "words": "", "questions": [], "docs": task.get("docs")}).encode())
    put_in_line(number, task)


def recheck_policy(user, kit, number):
    if hosted():
        return False
    previous = progress(number) or {}
    task = {"number": number, "do": "check_policy", "form": form_of(kit), "docs": previous.get("docs") or {}}
    if not task["form"]:
        return False
    private_write(STATUS / f"{number}.json", json.dumps({
        "v": VERSION, "state": "filling", "words": "Checking the employer’s current rules",
        "questions": [], "docs": task["docs"], "filled": previous.get("filled", []),
    }).encode())
    put_in_line(number, task)
    return True


def save_answer_file(number, label, upload):
    if hosted():
        st.info("This attachment must be uploaded on the employer's website.")
        return None
    if upload.size > 10 * 1024 * 1024:
        st.error("Choose a file of 10 MB or less.")
        return None
    name = Path(upload.name).name
    key = hashlib.sha256(label.encode()).hexdigest()[:16]
    path = FILES / number / "attachments" / key / name
    private_write(path, upload.getvalue())
    return str(path)


def answer_for_job(user, kit, number, given):
    # The person's answers go into the open form. If it was closed in the meantime, the form is filled in again
    if hosted():
        return tell_helper(number, "answer", changes=given)
    return tell_helper(number, "answer", changes=given, again=make_task(user, kit, number))


def progress(number, user=None):
    if hosted():
        from cloud_queue import progress as hosted_progress
        user = user or current_user()
        return hosted_progress(user, number) if user else None
    path = STATUS / f"{number}.json"
    try:
        now, age = json.loads(path.read_text()), time.time() - path.stat().st_mtime
    except (OSError, ValueError):
        return None
    if now["state"] == "policy_clear" and any(no_ai_rule(rule) for rule in now.get("questions", [])):
        return {**now, "state": "skip", "words": "The employer explicitly requires applicants to avoid AI assistance. This application has not been sent."}
    # The saved questions remain actionable when a worker update closes the previous form.
    if now["state"] == "ask" and now.get("questions"):
        return now
    if now["state"] in ("failed", "skip", "sent"):
        return now
    if now.get("v") != VERSION or now["state"] not in SAYS:
        return {**now, "state": "failed", "words": "Dhruva was updated. Your saved answers and documents are ready for recovery.", "questions": []}
    if now["state"] in ("waiting", "filling") and age > 10 and not helper_alive():
        return {**now, "state": "failed", "words": "The background helper stopped. Your saved answers and documents are ready for recovery.", "questions": []}
    return now


def terminal_policy(now):
    return bool(now and now.get("state") == "skip" and
                any(no_ai_rule(rule) for rule in now.get("questions", [])))


def mark_unsent(number):
    if hosted():
        return
    private_write(STATUS / f"{number}.json", json.dumps({"v": VERSION, "state": "failed", "words": "Not sent yet. Press Try again, and Dhruva sends it.", "questions": [], "filled": []}).encode())


def picture(number):
    if hosted():
        return None
    path = STATUS / f"{number}.jpg"
    return path.read_bytes() if path.exists() else None


def stop(number):
    if hosted():
        from cloud_queue import request_action, stop as stop_cloud
        user = current_user()
        changed = bool(user and (stop_cloud(user, number) or request_action(user, number, "close")))
        if changed:
            wake_worker()
        return changed
    if helper_alive():
        put_in_line(number, {"number": number, "do": "close"})
        (STATUS / f"{number}.json").unlink(missing_ok=True)
        (STATUS / f"{number}.jpg").unlink(missing_ok=True)
    else:
        clear(number)


def clear(number):
    if hosted():
        return
    for folder in (STATUS, QUEUE):
        (folder / f"{number}.json").unlink(missing_ok=True)
    (STATUS / f"{number}.jpg").unlink(missing_ok=True)
    shutil.rmtree(FILES / number, ignore_errors=True)


def for_everyone(q, company):
    # May this answer be used for other companies too? Not essays, files, legal promises or questions about one company
    first = simple(company).split()[:1]
    return q["kind"] in ("choice", "text") and not q.get("legal") and not q.get("self") and not (first and first[0] in simple(q["label"]).split())


def share_answers(user):
    """One answer helps every job that asks the same thing. Returns how many jobs could go on."""
    from form_answers import remembered
    from kit import number_for
    own, moved = {simple(label): value for label, value in load_answers(user).get("own", {}).items()}, 0
    for kit in load_applications(user):
        if kit["status"] != "Ready":
            continue
        number = number_for(kit["url"], user)
        now = progress(number, user) or {}
        questions = now.get("questions") or []
        if now.get("state") != "ask" or not questions:
            continue
        given = {}
        for q in questions:
            value = kit.get("own", {}).get(simple(q["label"]))
            if value is None and for_everyone(q, kit["company"]):
                value = remembered(q["label"], own)
            if value is None or (q["options"] and any(one not in q["options"] for one in (value if isinstance(value, list) else [value]))) or length_problem(value if isinstance(value, str) else "", q.get("max_chars"), q.get("max_words")):
                break
            given[q["label"]] = value
        else:
            if answer_for_job(user, kit, number, given) is not False:
                moved += 1
    return moved


def remember_own(user, kit, given, everywhere):
    # Answers to a company's own questions. "everywhere" = use them for other companies too
    kit.setdefault("own", {}).update({simple(label): value for label, value in given.items()})
    save_application(user, kit)
    if everywhere:
        answers = load_answers(user)
        answers.setdefault("own", {}).update({simple(label): value for label, value in given.items() if label in everywhere})
        save_answers(user, answers)
