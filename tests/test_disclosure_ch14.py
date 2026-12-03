"""Requirement 2.1.3 on the web page: each displayed result states the emission factor source, the factor version and the distance convention.

Written in Chapter 14 after verification activity TC.4 found that the plan page named the source but not the version or the convention
(non-conformance NC-1, Chapter 14 report, Section 5.5). Skipped when Flask is not installed.

Run:  python -m unittest discover -s tests -t .
"""
import os
import re
import unittest
from html import unescape
from unittest import mock

try:
    from src.c1_web_front_end.web_app import create_app
    from tests.webhelper import make_client
except ImportError:  # Flask is the only non-standard dependency
    create_app = make_client = None

from src.c0_2_reference_data.published_factors import default_factor_set
from src.c3_data_adapter import reset_confirmed

PLACES = {"origin": "Cornell Arts Quad", "destination": "Ithaca Commons"}


def visible_text(page: bytes) -> str:
    html = re.sub(r"(?is)<(script|style).*?</\1>", " ", page.decode("utf-8"))
    return re.sub(r"\s+", " ", unescape(re.sub(r"(?s)<[^>]+>", " ", html)))


@unittest.skipIf(create_app is None, "Flask not installed")
class TestResultDisclosure(unittest.TestCase):
    def setUp(self):
        reset_confirmed()
        self.addCleanup(reset_confirmed)
        no_key = mock.patch.dict(os.environ)
        no_key.start()
        os.environ.pop("ORS_API_KEY", None)
        self.addCleanup(no_key.stop)
        no_weather = mock.patch("src.c3_data_adapter.weather_adapter._http_json", side_effect=OSError)
        no_weather.start()
        self.addCleanup(no_weather.stop)
        self.client = make_client()

    def plan_text(self, **extra):
        response = self.client.post("/", data=dict(PLACES, **extra))
        self.assertEqual(response.status_code, 200)
        return visible_text(response.data)

    def test_the_plan_page_names_the_factor_source(self):
        self.assertIn("EPA GHG Emission Factors Hub", self.plan_text())

    def test_the_plan_page_states_the_factor_version_in_use(self):
        text = self.plan_text()
        self.assertIn(default_factor_set().version, text)  # read from the factor set, not typed: the page cannot drift from it

    def test_the_plan_page_states_the_distance_convention(self):
        text = self.plan_text().lower()
        self.assertIn("one-way", text)
        self.assertIn("route distance", text)

    def test_the_three_items_are_on_a_page_with_a_bike_listed_too(self):
        text = self.plan_text(have=["bike"])
        for item in ("EPA GHG Emission Factors Hub", default_factor_set().version, "one-way"):
            self.assertIn(item, text)

    def test_the_form_before_any_plan_makes_no_claim_about_a_result(self):
        text = visible_text(self.client.get("/").data)
        self.assertNotIn(default_factor_set().version, text)  # nothing is displayed yet, so nothing is disclosed
