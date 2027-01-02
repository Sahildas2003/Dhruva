"""Recovery links, concurrency, session revocation and recovery-screen checks."""
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import account
import password_reset as recovery
from db import open_db
from streamlit.testing.v1 import AppTest


class RecoveryChecks(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.patches = [patch('db.DB_PATH', Path(self.folder.name)/'test.db'),
                        patch('db.secret', return_value=None), patch('password_reset.secret', return_value=None),
                        patch('password_reset.mail_ready', return_value=True),
                        patch('password_reset.visitor', return_value='synthetic-visitor'),
                        patch('password_reset.send_mail', side_effect=self.capture)]
        for item in self.patches: item.start()
        self.messages = []
        self.email = 'recovery@example.invalid'
        db = open_db()
        salt = '11'*16
        db.execute("INSERT INTO people VALUES (?, 'password', ?, ?, ?, ?)",
                   (self.email, 'Synthetic', salt, account.scramble('original-password', salt), '2027-01-02'))
        db.execute('INSERT INTO sessions VALUES (?, ?, ?)', ('old-session', self.email, 9999999999))
        db.commit(); db.close()

    def tearDown(self):
        for item in reversed(self.patches): item.stop()
        self.folder.cleanup()

    def capture(self, address, subject, text, page):
        self.messages.append((address, subject, text, page))
        return None

    def issue(self):
        self.assertIsNone(recovery.request_reset(self.email))
        link = next(word for word in self.messages[-1][2].split() if word.startswith('https://'))
        return parse_qs(urlsplit(link).query)['reset'][0]

    def test_single_use_hash_expiry_and_session_revocation(self):
        token = self.issue()
        db = open_db()
        rows = db.execute('SELECT token FROM password_resets').fetchall()
        self.assertEqual(rows, [(account.fingerprint(token),)])
        self.assertNotEqual(rows[0][0], token)
        db.close()
        self.assertTrue(recovery.valid_reset(token))
        self.assertIsNone(recovery.reset_password(token, 'replacement-password'))
        self.assertFalse(recovery.valid_reset(token))
        self.assertEqual(recovery.reset_password(token, 'another-password'), recovery.INVALID)
        db = open_db()
        salt, encoded = db.execute("SELECT salt, password FROM people WHERE email = ?", (self.email,)).fetchone()
        self.assertEqual(encoded, account.scramble('replacement-password', salt))
        self.assertNotEqual(encoded, account.scramble('original-password', salt))
        self.assertEqual(db.execute('SELECT COUNT(*) FROM sessions').fetchone()[0], 0)
        db.close()
        fresh = self.issue()
        with patch('password_reset.time.time', return_value=9999999999):
            self.assertFalse(recovery.valid_reset(fresh))
            self.assertEqual(recovery.reset_password(fresh, 'other-password'), recovery.INVALID)

    def test_new_link_replaces_old_and_only_one_concurrent_redemption(self):
        old, fresh = self.issue(), self.issue()
        self.assertFalse(recovery.valid_reset(old))
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _: recovery.reset_password(fresh, 'replacement-password'), range(2)))
        self.assertEqual(outcomes.count(None), 1)
        self.assertEqual(outcomes.count(recovery.INVALID), 1)

    def test_unknown_google_limits_and_delivery_failure(self):
        self.assertIsNone(recovery.request_reset('missing@example.invalid'))
        self.assertEqual(self.messages, [])
        db = open_db()
        db.execute("INSERT INTO people VALUES (?, 'google', ?, NULL, NULL, ?)",
                   ('google@example.invalid', 'Synthetic Google', '2027-01-02'))
        db.commit(); db.close()
        self.assertIsNone(recovery.request_reset('google@example.invalid'))
        self.assertEqual(self.messages, [])
        for _ in range(5): recovery.request_reset(self.email)
        self.assertEqual(len(self.messages), 3)
        self.assertIsNotNone(recovery.request_reset('invalid-address'))
        with patch('password_reset.mail_ready', return_value=False):
            self.assertEqual(recovery.request_reset(self.email), recovery.UNAVAILABLE)
        with patch('password_reset.send_mail', return_value='synthetic delivery failure'):
            db = open_db(); db.execute('DELETE FROM tries'); db.commit(); db.close()
            self.assertIsNone(recovery.request_reset(self.email))
            db = open_db(); self.assertEqual(db.execute('SELECT COUNT(*) FROM password_resets').fetchone()[0], 0); db.close()

    def test_recovery_screens_and_password_confirmation(self):
        with patch('mailer.mail_ready', return_value=True), patch('password_reset.request_reset', return_value=None) as request:
            app = AppTest.from_string('from gate import show_gate\nshow_gate()', default_timeout=15)
            app.session_state['gate_step'] = 'forgot'
            app.run(); self.assertFalse(app.exception)
            app.text_input[0].set_value(self.email)
            next(item for item in app.button if item.label == 'Send reset link').click().run()
            request.assert_called_once_with(self.email)
            self.assertTrue(app.success)
        with patch('password_reset.valid_reset', return_value=True), patch('password_reset.reset_password', return_value=None) as reset:
            app = AppTest.from_string('from gate import show_gate\nshow_gate()', default_timeout=15)
            app.session_state['password_reset_token'] = 'A'*43
            app.run(); self.assertFalse(app.exception)
            app.text_input[0].set_value('replacement-password')
            app.text_input[1].set_value('different-password')
            next(item for item in app.button if item.label == 'Reset password').click().run()
            self.assertTrue(app.error); reset.assert_not_called()
            app.text_input[1].set_value('replacement-password')
            next(item for item in app.button if item.label == 'Reset password').click().run()
            self.assertFalse(app.exception)
            reset.assert_called_once_with('A'*43, 'replacement-password')
            self.assertTrue(app.success)


if __name__ == '__main__': unittest.main()
