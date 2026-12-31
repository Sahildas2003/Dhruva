"""Synthetic browser and scheduling smoke test for a disposable database.
All browser traffic is fulfilled locally. No employer is contacted.
"""
import os
import sys
import time
import threading
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
url = os.environ.get('DHRUVA_STAGING_DATABASE_URL')
if not url:
    raise SystemExit('Configure a disposable staging database.')
os.environ['DATABASE_URL'] = url
os.environ['DHRUVA_HOSTED'] = '1'
os.environ['DHRUVA_CLOUD_WORKER_ENABLED'] = '1'
os.environ['DHRUVA_CLOUD_ALLOW_SUBMIT'] = '1'  # synthetic form only

import cloud_queue as queue
import cloud_worker
import scheduler
from account import save_profile, save_answers, save_application, load_applications
from db import open_db
from kit import number_for
from resume_parts import split_resume
from playwright.sync_api import sync_playwright

FORM = '''<html><body><form id="application"><label for="first_name">First name</label>
<input id="first_name" name="first_name" required>
<label for="challenge">Describe a project you are proud of</label>
<textarea id="challenge" name="challenge" required maxlength="255"></textarea>
<button type="submit">Submit application</button></form>
<script>document.querySelector('form').addEventListener('submit', event => {
  event.preventDefault(); document.body.innerHTML = '<form><label for="security-input">Verification code</label><input id="security-input" required><button type="submit">Submit application</button></form>';
  document.querySelector('form').addEventListener('submit', event => {event.preventDefault(); if(document.querySelector('#security-input').value === '123456') document.body.innerHTML = '<h1>Thank you for applying.</h1>';});
});</script></body></html>'''


def wait_for(user, number, wanted, seconds=35):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        status = queue.progress(user, number) or {}
        if status.get('state') == wanted:
            return status
        if status.get('state') in ('unsure', 'skip'):
            raise AssertionError(f'Unexpected state: {status.get("state")} {status.get("words")}')
        time.sleep(0.2)
    raise AssertionError(f'Timed out waiting for {wanted}: {queue.progress(user, number)}')


def documents(task):
    # Test the application and consent workflow without calling Gemini.
    Path(task['resume']).write_bytes(b'synthetic file')
    task['docs'] = {'resume': 'Synthetic application-specific resume', 'letter': 'Synthetic application-specific cover letter'}


def main():
    user = f'mail:worker-test-{uuid4().hex}@example.invalid'
    other = f'mail:other-{uuid4().hex}@example.invalid'
    posting = 'https://job-boards.greenhouse.io/synthetic/jobs/1234'
    number = number_for(posting, user)
    today = datetime.now(timezone.utc).date().isoformat()
    schedule = {'id': 'synthetic-plan', 'zone': 'UTC', 'first': today, 'last': today, 'start': '00:00', 'end': '23:59', 'enabled': True, 'authorized': True}
    try:
        profile = split_resume('Synthetic Applicant\nsynthetic@example.invalid\nSUMMARY\nPython development and SQL practice.\nSKILLS\nPython, SQL')
        save_profile(user, profile)
        save_answers(user, {'send_without_review': True})
        save_application(user, {'url': posting, 'form': posting, 'company': 'Synthetic employer', 'title': 'Test engineer', 'place': 'Remote', 'description': 'Synthetic fixture', 'status': 'Ready', 'dates': {'Ready': today}, 'own': {}, 'serial_waiting': True})
        scheduler.save_schedule(user, schedule)
        due = scheduler.window(schedule, datetime.fromisoformat(today+'T12:00:00+00:00'))
        assert due and due[0] == today
        assert scheduler.window(schedule, datetime.fromisoformat(today+'T23:59:00+00:00')) is None
        assert scheduler.permitted(user, time.time()+120, schedule['id'])
        assert not scheduler.permitted(user, time.time()-1, schedule['id'])
        assert not scheduler.permitted(other, time.time()+120, schedule['id'])
        assert queue.enqueue(user, number, posting, {'auto': True})
        claim = queue.claim(); assert claim and claim['user'] == user

        def run():
            with sync_playwright() as play:
                browser = play.chromium.launch(headless=True, **({"channel": "chrome"} if sys.platform == "darwin" else {}))
                try:
                    cloud_worker.run_claim(claim, browser, idle_seconds=45,
                        configure_context=lambda context: context.route('**/*', lambda route: route.fulfill(status=200, content_type='text/html', body=FORM)))
                finally:
                    browser.close()

        with patch('form_filler.make_documents', documents), patch('tailor.answer_form', return_value=({}, None)), patch('mailer.tell_applied'):
            thread = threading.Thread(target=run, daemon=True)
            thread.start()
            question = wait_for(user, number, 'ask')
            label = question['questions'][0]['label']
            assert 'project' in label.lower() and question['questions'][0]['max_chars'] == 255
            assert not queue.request_action(other, number, 'answer', {'changes': {label: 'Unauthorized'}})
            assert queue.request_action(user, number, 'answer', {'changes': {label: 'Built a synthetic Python report.'}})
            wait_for(user, number, 'code')
            assert queue.request_action(user, number, 'code', {'code': '123456'})
            wait_for(user, number, 'sent')
            thread.join(timeout=10)
            assert not thread.is_alive()
        saved = load_applications(user)[0]
        assert saved['status'] == 'Applied' and saved['proof']
        assert saved['resume'] and saved['letter']
        assert queue.progress(other, number) is None
        print('PASS: scheduled time window, isolated browser, employer character limit, question continuation, code verification, application-specific documents and confirmation.')
    finally:
        db = open_db()
        try:
            for table in ('cloud_commands', 'cloud_applications', 'schedules', 'schedule_runs', 'applications', 'profiles', 'answers', 'ai_use'):
                db.execute(f'DELETE FROM {table} WHERE "user" IN (?, ?)', (user, other))
            db.commit()
        finally:
            db.close()

if __name__ == '__main__':
    main()
