"""Chapter 13 integration checks: the language-model boundary as the web page sees it (ADR 0013).

They cover the three things integration found that component tests had not:
  D-1  the model's first call (loading) is longer than the 2 s budget, so it is warmed at start-up;
  D-2  nothing on the page said who wrote the explanation, so a grader could not tell model from template;
  and the end-to-end containment path: a well-formed but wrong model reply never reaches the page.
No real model is used here; docs/ch13/integration/run_integration.py runs the same checks against a real one.

Run:  python -m unittest discover -s tests -t .
"""

import unittest
from unittest import mock

from src.c2_application_service import recommend_mode
from src.c4_explanation_model import explainer, warm_model
from src.c4_explanation_model.model_client import ModelUnavailable
from src.interfaces import ModeComparison, WeatherForecast


def row(mode, minutes, co2e_g, drive_g=1000):
    return ModeComparison(mode, 3.0, minutes, co2e_g, drive_g - co2e_g, "test")


ROWS = (row("drive", 8, 1000), row("walk", 20, 0), row("bus", 18, 400))
DRY = WeatherForecast(precipitation_mm=0.0, forecast_timestamp="t", temperature_c=15.0, wind_kmh=10.0)
TEMPLATE = ("Recommended: walk - 20 min and an estimated 0 g CO2e, an estimated 1000 g less than driving; "
            "12 min more than the fastest (drive).")


class Fake:
    def __init__(self, reply=None, error=None):
        self.reply, self.error, self.timeout_s, self.calls = reply, error, 2.0, []

    def generate(self, prompt):
        self.calls.append((prompt, self.timeout_s))
        if self.error:
            raise self.error
        return self.reply


class IntegrationCase(unittest.TestCase):
    def setUp(self):
        explainer.reset_stats()
        self.addCleanup(explainer.set_client, None)


class TestWarmUp(IntegrationCase):
    def test_warm_up_is_off_unless_the_local_model_is_switched_on(self):
        with mock.patch.dict("os.environ", {"ECOCOMMUTE_EXPLAINER": "template"}):
            self.assertEqual(warm_model(), "off")

    def test_warm_up_asks_the_model_once_with_a_long_timeout_and_restores_the_short_one(self):
        fake = Fake("ready")
        explainer.set_client(fake)
        self.assertEqual(warm_model(timeout_s=90), "ready")
        self.assertEqual([t for _, t in fake.calls], [90])
        self.assertEqual(fake.timeout_s, 2.0)

    def test_a_model_that_is_down_is_reported_not_raised(self):
        explainer.set_client(Fake(error=ModelUnavailable("refused")))
        self.assertEqual(warm_model(), "unavailable: refused")


class TestWhoWroteTheExplanation(IntegrationCase):
    def recommend(self, client):
        explainer.set_client(client)
        return recommend_mode(ROWS, DRY)

    def test_template_when_no_model_is_set(self):
        rec = self.recommend(None)
        self.assertEqual((rec.mode, rec.reason, rec.reason_source), ("walk", TEMPLATE, "template"))

    def test_model_text_that_passes_the_guardrail_is_labelled_model(self):
        good = ("We recommend walking: about 20 min and an estimated 0 g CO2e, an estimated 1000 g less than "
                "driving, and 12 min more than the fastest (drive).")
        rec = self.recommend(Fake(good))
        self.assertEqual((rec.reason, rec.reason_source), (good, "model"))

    def test_well_formed_but_wrong_model_text_is_replaced_by_the_template(self):
        wrong = ("We recommend walking: about 20 min and an estimated 0 g CO2e, an estimated 1000 g less than "
                 "driving, and it is also the fastest option, 40 percent cheaper.")
        rec = self.recommend(Fake(wrong))
        self.assertEqual((rec.reason, rec.reason_source), (TEMPLATE, "template-fallback"))
        self.assertEqual(explainer.explanation_stats()["fallback_rejected"], 1)


class TestPage(IntegrationCase):
    def test_the_plan_page_carries_the_source_of_the_explanation(self):
        try:
            from tests.webhelper import make_client
        except ImportError:
            self.skipTest("Flask is not installed")
        from src.interfaces import CommutePlan, Place
        from src.c1_web_front_end import web_app
        rec = recommend_mode(ROWS, DRY)
        place = Place("A", 42.45, -76.48, "test")
        plan = CommutePlan(place, place, ROWS, rec, (), None, (), "")
        client = make_client()
        with mock.patch.object(web_app, "plan_commute", return_value=plan), \
                mock.patch.object(web_app, "_map_places", return_value=[]):
            html = client.post("/", data={"origin": "A", "destination": "B"}).get_data(as_text=True)
        self.assertIn('data-explainer="template"', html)
        self.assertIn("Recommended: walk", html)


class TestRoutingHostMove(unittest.TestCase):
    """Defect D-3: api.openrouteservice.org was retired on 2026-11-24 (410 Gone); the adapter now asks api.heigit.org."""

    def test_defaults_point_at_the_new_hosts(self):
        from src.c3_data_adapter import route_adapter as ra
        with mock.patch.dict("os.environ", {"ORS_GEOCODE_URL": ""}):
            if ra.ORS_BASE == ra.DEFAULT_ORS_BASE:
                self.assertEqual(ra.geocode_base(), "https://api.heigit.org/pelias/v1")
        self.assertEqual(ra.DEFAULT_ORS_BASE, "https://api.heigit.org/openrouteservice")
        self.assertNotIn("api.openrouteservice.org", ra.DEFAULT_ORS_BASE + ra.DEFAULT_GEOCODE_BASE)

    def test_a_test_server_base_keeps_the_old_geocode_path_and_an_override_wins(self):
        from src.c3_data_adapter import route_adapter as ra
        with mock.patch.object(ra, "ORS_BASE", "http://127.0.0.1:9"), mock.patch.dict("os.environ", {"ORS_GEOCODE_URL": ""}):
            self.assertEqual(ra.geocode_base(), "http://127.0.0.1:9/geocode")
            with mock.patch.dict("os.environ", {"ORS_GEOCODE_URL": "http://example.test/g/"}):
                self.assertEqual(ra.geocode_base(), "http://example.test/g")

    def test_a_410_gone_answer_gives_labelled_estimates_not_an_error(self):
        import urllib.error
        from src.c3_data_adapter import route_adapter as ra
        gone = urllib.error.HTTPError("https://old.example/", 410, "Gone", {}, None)
        origin, dest = ra.geocode("Cornell Gates Hall"), ra.geocode("Collegetown")
        with mock.patch.dict("os.environ", {"ORS_API_KEY": "test-key"}), mock.patch.object(ra, "_ors_route", side_effect=gone):
            ra._route_cache.clear()
            routes = ra.get_route_options(origin, dest)
        self.assertEqual(len(routes), 3)
        self.assertTrue(all("estimate" in r.source for r in routes))
        ra._route_cache.clear()


if __name__ == "__main__":
    unittest.main()
