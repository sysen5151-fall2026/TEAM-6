"""C.0.7 reporting (requirements 2.2.1, 2.2.2, 2.2.3, 2.3.3, 2.3.4, 2.3.7) and the availability tool (2.2.4).

Run:  python -m unittest discover -s tests -t .
"""
import http.server
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path

from src import service_check
from src.c0_7_reporting import (MIN_GROUP, export_approved_aggregates, participation_summary, pilot_measures,
                                suppress_small_groups)
from src.c2_application_service import accounts
from src.c3_data_adapter import SqliteTrips, app_db
from src.interfaces import ConfirmedTrip

DAY = "2026-11-10"


def trip(day=DAY, diff=100.0, co2=300.0, dest="Ithaca Commons"):
    return ConfirmedTrip(day, "walk", "Collegetown", dest, 2.0, co2, diff, "walk")


def make_db():
    return app_db.connect(Path(tempfile.mkdtemp()) / "app.sqlite")


def add_commuters(db, n, trips_each=1, day=DAY, prefix="user"):
    ids = []
    for i in range(n):
        uid = accounts.create_user(db, f"{prefix}{i:04d}", "a long enough password", now=1762000000)  # 2025-11-01
        store = SqliteTrips(db, uid)
        for k in range(trips_each):
            store.add(trip(day, dest=f"Place {k}"))
        ids.append(uid)
    return ids


class TestSuppression(unittest.TestCase):
    def test_a_group_below_five_is_never_reported_for_group_sizes_one_to_ten(self):  # 2.2.3 acceptance: sizes 1 to 10
        result = suppress_small_groups({f"group{n}": n for n in range(1, 11)})
        self.assertEqual(sum(1 for n in result.values() if n is not None and n < MIN_GROUP), 0)
        self.assertEqual([k for k, v in result.items() if v is None], ["group1", "group2", "group3", "group4"])
        self.assertEqual(result["group5"], 5)

    def test_the_threshold_is_five_by_default(self):
        self.assertEqual(MIN_GROUP, 5)


class TestSummary(unittest.TestCase):
    def test_enrollment_weekly_active_and_total_co2e_for_a_period(self):  # 2.2.1
        db = make_db()
        add_commuters(db, 6, trips_each=2)
        s = participation_summary(db, "2026-11-01", "2026-11-14")
        self.assertEqual(s["enrollment_count"], 6)
        self.assertEqual(s["weekly_active_count"], 6)
        self.assertEqual(s["total_co2e_g"], 6 * 2 * 300.0)
        self.assertEqual(s["notes"], [])

    def test_a_small_cohort_is_suppressed_not_reported(self):  # 2.2.3 in the summary
        db = make_db()
        add_commuters(db, 3)
        s = participation_summary(db, "2026-11-01", "2026-11-14")
        self.assertIsNone(s["enrollment_count"])
        self.assertIsNone(s["total_co2e_g"])
        self.assertEqual(len(s["notes"]), 3)

    def test_demo_accounts_are_not_counted(self):
        db = make_db()
        add_commuters(db, 5)
        accounts.create_user(db, "sampleuser", "a long enough password", demo=True, now=1762000000)
        self.assertEqual(participation_summary(db, "2026-11-01", "2026-11-14")["enrollment_count"], 5)

    def test_the_summary_holds_no_user_name_trip_or_place(self):  # 2.2.2
        db = make_db()
        add_commuters(db, 6)
        text = json.dumps(participation_summary(db, "2026-11-01", "2026-11-14"))
        for word in ("user000", "Collegetown", "Ithaca Commons", "Place 0"):
            self.assertNotIn(word, text)


class TestExportAndMeasures(unittest.TestCase):
    def test_the_export_holds_exactly_the_approved_aggregates(self):  # 2.3.7
        db = make_db()
        add_commuters(db, 6)
        s = participation_summary(db, "2026-11-01", "2026-11-14")
        path = export_approved_aggregates(s, Path(tempfile.mkdtemp()) / "out" / "aggregates.json")
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["enrollment_count"], s["enrollment_count"])
        self.assertEqual(data["total_co2e_g"], s["total_co2e_g"])
        self.assertNotIn("user0000", path.read_text(encoding="utf-8"))

    def test_a_suppressed_figure_is_not_exported_as_a_number(self):
        db = make_db()
        add_commuters(db, 2)
        path = export_approved_aggregates(participation_summary(db, "2026-11-01", "2026-11-14"), Path(tempfile.mkdtemp()) / "a.json")
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertIsNone(data["enrollment_count"])
        self.assertTrue(data["suppressed_figures"])

    def test_the_pilot_measures_list_says_what_is_not_measured(self):  # 2.3.4
        db = make_db()
        add_commuters(db, 6)
        rows = pilot_measures(db, "2026-11-01", "2026-11-14")
        self.assertEqual([r for r in rows if r[1] == "Enrollment count"][0][2], 6)
        self.assertTrue(any(r[2] is None and r[3].startswith("not measured") for r in rows))


class TestPilotCohort(unittest.TestCase):
    def test_500_accounts_enter_trips_and_the_summary_runs_without_failure(self):  # 2.3.3 acceptance: 500 test accounts
        db = make_db()
        started = time.perf_counter()
        add_commuters(db, 500, trips_each=2)
        s = participation_summary(db, "2026-11-01", "2026-11-14")
        self.assertEqual(s["enrollment_count"], 500)
        self.assertEqual(s["weekly_active_count"], 500)
        self.assertEqual(db.execute("SELECT COUNT(*) FROM trips").fetchone()[0], 1000)
        self.assertLess(time.perf_counter() - started, 120)


class _Quiet(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


class TestAvailability(unittest.TestCase):
    def test_a_running_service_passes_a_stopped_one_fails_and_the_share_is_computed(self):  # 2.2.4
        server = http.server.HTTPServer(("127.0.0.1", 0), _Quiet)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}"
        ok, _seconds = service_check.check(url)
        self.assertTrue(ok)
        server.shutdown()
        server.server_close()
        down, _ = service_check.check(url, timeout=1)
        self.assertFalse(down)
        self.assertEqual(service_check.availability([True] * 199 + [False]), 99.5)
        with self.assertRaises(ValueError):
            service_check.availability([])


if __name__ == "__main__":
    unittest.main()
