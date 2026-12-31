"""Account revocation and concurrent quota checks on a disposable PostgreSQL database."""
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
url = os.environ.get('DHRUVA_STAGING_DATABASE_URL')
if not url:
    raise SystemExit('Set DHRUVA_STAGING_DATABASE_URL to a disposable PostgreSQL database.')
os.environ['DATABASE_URL'] = url
os.environ['DHRUVA_HOSTED'] = '1'

import account
from db import open_db


def main():
    suffix = uuid4().hex
    alice, bob = (f'mail:{name}-{suffix}@example.invalid' for name in ('alice','bob'))
    day = datetime.now(timezone.utc).date().isoformat()
    db = open_db()
    try:
        assert not db.execute('SELECT 1 FROM ai_global WHERE day = ?', (day,)).fetchone(), 'Use a fresh staging database'
        assert not db.execute('SELECT 1 FROM ai_use WHERE day = ?', (day,)).fetchone(), 'Use a fresh staging database'
    finally:
        db.close()
    try:
        with patch.object(account, 'AI_PER_PERSON', 5), patch.object(account, 'AI_PER_DAY', 7):
            with ThreadPoolExecutor(max_workers=6) as pool:
                outcomes = list(pool.map(account.use_ai, [alice]*10 + [bob]*10))
            assert outcomes.count(None) == 7
            db = open_db()
            try:
                counts = dict(db.execute('SELECT "user", times FROM ai_use WHERE day = ?', (day,)).fetchall())
                assert max(counts.values()) <= 5
                assert sum(counts.values()) == 7
                assert db.execute('SELECT times FROM ai_global WHERE day = ?', (day,)).fetchone()[0] == 7
                token = 'synthetic-session-token'
                db.execute('INSERT INTO sessions VALUES (?, ?, ?)', (account.fingerprint(token), alice.removeprefix('mail:'), time.time()+60))
                db.commit()
            finally:
                db.close()
            state = {'mail_user': alice.removeprefix('mail:'), 'ticket': token, 'resume_text': 'synthetic'}
            with patch.object(account.st, 'session_state', state), patch.object(account.st, 'context', SimpleNamespace(cookies={})):
                assert account.mail_user() == alice.removeprefix('mail:')
                account.delete_account(alice)
                assert account.mail_user() is None and not state
            assert account.use_ai(bob) is not None
            db = open_db()
            try:
                assert not db.execute('SELECT 1 FROM ai_use WHERE "user" = ?', (alice,)).fetchone()
                assert db.execute('SELECT times FROM ai_global WHERE day = ?', (day,)).fetchone()[0] == 7
            finally:
                db.close()
        print('PASS: concurrent AI cost caps, account deletion revokes open sessions, and deletion cannot reset the daily global budget.')
    finally:
        account.delete_account(alice)
        account.delete_account(bob)
        db = open_db()
        try:
            db.execute('DELETE FROM ai_global WHERE day = ?', (day,))
            db.commit()
        finally:
            db.close()

if __name__ == '__main__':
    main()
