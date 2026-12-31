"""Exercise queue concurrency against a disposable PostgreSQL database.

Run with DHRUVA_STAGING_DATABASE_URL set to a newly created, empty database.
All records created here use synthetic accounts and are removed at exit.
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
url = os.environ.get('DHRUVA_STAGING_DATABASE_URL')
if not url:
    raise SystemExit('Set DHRUVA_STAGING_DATABASE_URL to a disposable PostgreSQL database.')
os.environ['DATABASE_URL'] = url
os.environ['DHRUVA_HOSTED'] = '1'

import cloud_queue as queue
from db import open_db


def main():
    suffix = uuid4().hex
    alice, bob = (f'{name}-{suffix}@example.invalid' for name in ('alice', 'bob'))
    try:
        for user, number in ((alice, 'a1'), (alice, 'a2'), (bob, 'b1')):
            assert queue.enqueue(user, number, f'https://example.invalid/{number}')
        assert not queue.enqueue(alice, 'a1', 'https://example.invalid/a1')
        with ThreadPoolExecutor(max_workers=6) as pool:
            claims = [claim for claim in pool.map(lambda _: queue.claim(), range(6)) if claim]
        # A competing claim can legitimately lose its race; then claim the other account.
        while len(claims) < 2:
            claim = queue.claim()
            assert claim is not None
            claims.append(claim)
        assert len(claims) == 2 and {claim['user'] for claim in claims} == {alice, bob}
        assert queue.claim() is None
        first = next(claim for claim in claims if claim['user'] == alice)
        number, token = first['number'], first['lease_token']
        assert queue.progress(bob, number) is None
        assert queue.update(alice, number, token, {'state': 'ask', 'docs': {'resume': 'synthetic'}})
        assert not queue.request_action(bob, number, 'answer', {'changes': {'q': 'wrong account'}})
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda _: queue.request_action(alice, number, 'answer', {'changes': {'q': 'answer'}}), range(6)))
        assert sum(results) == 1
        assert queue.take_command(alice, number, token)['action'] == 'answer'
        assert queue.take_command(alice, number, token) is None
        assert queue.update(alice, number, token, {'state': 'code'})
        assert queue.request_action(alice, number, 'code', {'code': '123456'})
        assert queue.take_command(alice, number, token)['payload']['code'] == '123456'
        assert queue.take_command(alice, number, token) is None
        assert queue.finish(alice, number, token, 'sent', {'words': 'Synthetic confirmation'})
        second = queue.claim(lease_seconds=0.2)
        assert second and second['user'] == alice and second['number'] != number
        time.sleep(0.3)
        assert queue.expire_leases() == 1
        assert queue.progress(alice, second['number'])['state'] == 'unsure'
        assert not queue.renew(alice, second['number'], second['lease_token'])
        assert queue.claim() is None
        assert queue.retry_review(alice, second['number'])
        retry = queue.claim()
        assert retry and retry['number'] == second['number']
        assert retry['lease_token'] != second['lease_token']
        assert not queue.finish(alice, retry['number'], second['lease_token'], 'sent', {})
        assert queue.finish(alice, retry['number'], retry['lease_token'], 'stopped', {})
        print('PASS: PostgreSQL concurrent claims, serial order, account isolation, command contention, code deletion, lease expiry, and explicit retry.')
        original = {'plan': ['synthetic'], 'jobs': []}
        report = {'plan': [], 'jobs': ['synthetic']}
        db = open_db()
        try:
            db.execute('INSERT INTO schedule_runs ("user", day, data) VALUES (?, ?, ?)', (alice, '2026-12-31', json.dumps(original)))
            db.commit()
        finally:
            db.close()
        posting = 'https://example.invalid/atomic'
        kit = {'url': posting, 'status': 'Ready'}
        assert not queue.enqueue(alice, 'atomic', posting, application=kit,
                                 scheduled_run=('2026-12-31', {'plan': []}, report))
        assert queue.progress(alice, 'atomic') is None
        from account import load_applications
        assert not load_applications(alice)
        assert queue.enqueue(alice, 'atomic', posting, application=kit,
                             scheduled_run=('2026-12-31', original, report))
        assert load_applications(alice) == [kit]
        assert not queue.enqueue(alice, 'atomic', posting, application={**kit, 'status': 'Saved'})
        assert load_applications(alice) == [kit]
        print('PASS: scheduled report, application and queue commit atomically; stale reports and duplicates leave no orphan records.')
    finally:
        db = open_db()
        try:
            for table in ('cloud_commands', 'cloud_applications', 'applications', 'schedule_runs'):
                db.execute(f'DELETE FROM {table} WHERE "user" IN (?, ?)', (alice, bob))
            db.commit()
        finally:
            db.close()


if __name__ == '__main__':
    main()
