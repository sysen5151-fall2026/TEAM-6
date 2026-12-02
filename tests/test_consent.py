"""Requirement 2.5.2: no trip is stored before the Commuter's consent is recorded.

Run:  python -m unittest discover -s tests -t .
"""
import unittest
from unittest import mock

try:
    from tests.test_auth_web import new_invite, token_of
    from tests.webhelper import make_client
except ImportError:  # Flask is the only non-standard dependency
    make_client = None

from src.c2_application_service import accounts
from src.c3_data_adapter import app_db

CONFIRM = {"origin": "Cornell Gates Hall", "destination": "Collegetown", "mode": "walk", "date": "2026-11-10", "when": "2026-11-10T09:00"}


def trip_count(client):
    db = app_db.connect(client.db_path)
    try:
        return db.execute("SELECT COUNT(*) FROM trips").fetchone()[0]
    finally:
        db.close()


@unittest.skipIf(make_client is None, "Flask not installed")
class TestConsent(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.dict("os.environ", {"ECOCOMMUTE_REQUIRE_CONSENT": "1"})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = make_client()

    def test_a_trip_without_consent_is_refused_and_not_stored(self):
        response = self.client.post("/confirm", data=CONFIRM)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].startswith("/consent"))
        self.assertEqual(trip_count(self.client), 0)

    def test_a_trip_with_consent_is_stored_and_the_audit_finds_a_consent_record_for_every_trip(self):
        self.assertEqual(self.client.post("/consent", data={"next": "/"}).status_code, 400)  # box not ticked
        self.assertEqual(self.client.post("/consent", data={"consent": "1", "next": "/"}).status_code, 302)
        self.assertEqual(self.client.post("/confirm", data=CONFIRM).status_code, 302)
        self.assertEqual(trip_count(self.client), 1)
        db = app_db.connect(self.client.db_path)
        try:
            unconsented = db.execute("SELECT COUNT(*) FROM trips t WHERE NOT EXISTS (SELECT 1 FROM consents c WHERE c.user_id = t.user_id)").fetchone()[0]
        finally:
            db.close()
        self.assertEqual(unconsented, 0)  # the measure of 2.5.2: stored trips without prior consent = 0

    def test_sign_up_needs_the_consent_box_and_records_it(self):
        anon = make_client(login=False)
        code = new_invite(anon)
        form = {"username": "newperson", "password": "a long password", "confirm": "a long password", "invite": code, "csrf_token": token_of(anon, "/register")}
        self.assertEqual(anon.post("/register", data=form, csrf=False).status_code, 400)
        response = anon.post("/register", data=dict(form, consent="1"), csrf=False)
        self.assertEqual(response.status_code, 302)
        db = app_db.connect(anon.db_path)
        try:
            uid = db.execute("SELECT id FROM users WHERE username = 'newperson'").fetchone()["id"]
            self.assertTrue(accounts.has_consent(db, uid))
        finally:
            db.close()

    def test_when_consent_is_not_required_the_earlier_behavior_is_unchanged(self):
        with mock.patch.dict("os.environ", {"ECOCOMMUTE_REQUIRE_CONSENT": "0"}):
            client = make_client(username="other")
            self.assertEqual(client.post("/confirm", data=CONFIRM).status_code, 302)
            self.assertEqual(trip_count(client), 1)


if __name__ == "__main__":
    unittest.main()
