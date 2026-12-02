"""Single source of the Chapter 13 tables: consolidated traceability, interfaces, defects, divergence records,
acquisitions, integration sequence, and the prompt-log analysis. The report, the model 11.6 builder and ADR 0014 all read
this file, so the three cannot disagree. Numbers that were measured are not typed here: they come from
docs/ch13/data/integration_results.json (written by docs/ch13/integration/run_integration.py).
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DATA = os.path.join(ROOT, "docs", "ch13", "data")


def results(name="integration_results.json"):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------------------------------------ traceability
# One row per stakeholder requirement of SPEC.md (38). Needs and titles are read from SPEC.md and the model by the
# builder; the function, module, test and status columns are the team's judgments made from the code and tests.
# status: B built and tested | P partly built or partly verified | N not built | A verified by analysis only | U built, not verified
TRACE = {
    "2.1.1": ("F.2.1", "c1/web_app.py (plan_page, confirm_page); c1/front_end.py; x1/commuter_sim.py", "test_web_app; test_uc1_walking_skeleton (end to end); harness I-01", "P",
              "The 30 s entry task was never timed (no pilot session). The typed-distance entry form was replaced by plan-first flow.", ["DR-01"]),
    "2.1.2": ("F.2.3, F.2.6", "c2/service.py; c2/comparison.py; c2/plan.py; c3/route_adapter.py; c3/dns_cache.py; c1/web_app.py", "test_uc1 (primary path, baseline); test_dispatch_guardrail; test_dns_cache; harness I-01 timing", "B",
              "3 s measured on one laptop: 20 sequential plans all inside 3 s; 8 simultaneous inside 3 s; 16 simultaneous not (see D-8).", ["DR-07"]),
    "2.1.3": ("F.2.2, F.2.6", "c0_2/select_emission_factor.py; c1/front_end.py; c1/templates/plan.html", "test_uc1 (discloses method); test_functional_requirements (5.4.2)", "B",
              "Inspection of 50 displayed results not yet done.", []),
    "2.1.4": ("F.2.5, F.2.2", "c2/recommendation.py; c2/plan.py; c2/service.py; c3/weather_adapter.py; c0_2/resolve_trip_forecast.py", "test_recommend (21); test_uc1 (rain, short dry trip); test_functional_requirements (5.4.4)", "B",
              "Weather is the current condition at the start place, not the forecast for the trip hour.", ["DR-05"]),
    "2.1.5": ("F.2.5", "c2/recommendation.py; c2/service.py", "test_uc1 (infeasible mode never recommended); test_recommend", "B",
              "The web page replaces the not-feasible setting with owned vehicles and time limits.", ["DR-04"]),
    "2.1.6": ("F.2.4", "c3/data_adapter.py (update_trends); c3/trip_store.py; c2/achievements.py", "test_trends (3); test_uc1 (baseline difference)", "P",
              "Cumulative difference is built; weekly and monthly totals sum all trips, with no date windows.", ["DR-11"]),
    "2.1.7": ("F.2.4", "c1/auth.py; c3/trip_store.py (per-account store); c3/app_db.py", "test_auth_web (49); test_accounts", "B", "Each account sees only its own trips.", []),
    "2.1.8": ("F.2.4", "c2/accounts.py (delete_user); c1/auth.py; c3/app_db.py (cascade); c1/web_app.py (reset_page)", "test_accounts; test_auth_web", "B",
              "Deletes the account and its trips; /reset is an orphan route (docs/route-table.md).", []),
    "2.1.9": ("F.2.6", "c1/templates/*.html", "test_accessibility (language, title, landmark, headings, labels, alt text, tab order on 7 pages)", "P", "Automated subset only: no conformance audit against the standard and no assistive-technology walkthrough has been done.", ["DR-12"]),
    "2.1.10": ("F.2.6", "c4/explainer.py; c4/guardrail.py; c4/model_client.py", "test_c4_guardrail (23); test_integration_ch13; test_uc1 (2 tests); harness I-07, I-08", "B",
               "Verified at the boundary by 40 real replies and 13 scripted wrong replies; the 50-explanation inspection is still open.", ["DR-02", "DR-03"]),
    "2.1.11": ("F.2.5, F.2.2", "c2/comparison.py; c2/plan.py; c3/route_adapter.py; c1/web_app.py", "test_routes (46); test_web_app (32); test_recommend; harness I-05", "B",
               "Live routing was dead on 2026-12-01 (host retired); fixed and re-checked live (D-3).", ["DR-08"]),
    "2.1.12": ("F.2.4", "c2/confirmation.py; c3/trip_store.py; c1/web_app.py (confirm_page)", "test_achievements (30)", "B", "", []),
    "2.1.13": ("F.2.6", "c2/achievements.py; c1/web_app.py", "test_achievements", "B", "", []),
    "2.1.14": ("F.2.4, F.2.6", "c2/achievements.py; c2/confirmation.py", "test_achievements", "B", "Two trips a day and 50 km are still project assumptions.", []),
    "2.1.15": ("F.2.5", "c2/bus_planner.py; c3/gtfs_store.py; update_transit.py", "test_transit (53); test_bus_options (28); harness I-06", "B",
               "Five transit tests skip when the feed index is not built, so CI does not run them (D-7). Feed terms unknown (TR.13).", []),
    "2.1.16": ("F.2.5, F.2.3", "c2/comparison.py; c2/confirmation.py; c2/plan.py", "test_carpool (13); test_web_app", "B", "The carpool factor is a labelled placeholder.", ["DR-06"]),
    "2.1.17": ("F.2.4", "c2/accounts.py; c3/app_db.py; c3/trip_store.py; c1/auth.py", "test_accounts (38); test_auth_web; harness I-09", "B", "", []),
    "2.1.18": ("F.2.2, F.2.1", "c3/route_adapter.py (suggest_places); c3/persistent_cache.py; c1/web_app.py (places_api)", "test_routes; test_persistent_cache (22); test_web_app; test_integration_ch13", "B",
               "The 90% target has not been measured; the geocoder moved to a new path (D-3).", ["DR-08"]),
    "2.2.1": ("F.2.7", "c0_7/summary.py (participation_summary)", "test_reporting (summary, suppression, no personal data)", "P", "Enrollment, weekly active and total CO2e for a period are computed with small-group suppression; there is no administrator page or sign-in role to ask for them (a command-line or code call only). The sponsor review against its reporting questions has not happened.", ["DR-09"]),
    "2.2.2": ("F.2.7", "c1/auth.py (community_trips); c2/achievements.py (campus_goal)", "test_auth_web (shared tree adds up as a total only)", "P",
              "The only aggregate is the campus tree total; there is no institutional summary to check.", ["DR-09"]),
    "2.2.3": ("F.2.7", "c0_7/summary.py (suppress_small_groups, MIN_GROUP)", "test_reporting (group sizes 1 to 10)", "B", "Applied to every figure of the participation summary. The campus tree total on the garden page is a sum of all accounts and is not suppressed. The value 5 awaits sponsor confirmation.", ["DR-09"]),
    "2.2.4": ("F.2.0, F.6", "service_check.py (check, availability)", "test_reporting (running and stopped service, 99.5 percent calculation)", "P", "The tool that measures availability exists; no pilot month has been measured and the product runs on a team laptop (TR.7).", ["DR-10"]),
    "2.2.5": ("F.2.6", "c2/achievements.py (campus_goal); c1/web_app.py (garden_page); c1/templates/garden.html", "test_achievements", "B", "22 kg per tree has no cited source (TR.12).", []),
    "2.3.1": ("F.3", "docs/ch11/sim/model.py (cost model of the Chapter 11 analysis)", "test_cost_analysis (selected alternative within its share and the baseline); analysis in Chapters 8-9 and 11", "A", "Verified by analysis for the one component the team costed; a whole-system cost is the sponsor review at each stage gate. No cost actuals recorded.", []),
    "2.3.2": ("F.2.4", "c3/trip_store.py; c3/app_db.py (trips.created_at)", "test_accounts (per-account trips)", "P", "A creation time is stored per trip; the weekly-active count is not built.", ["DR-09"]),
    "2.3.3": ("F.2.0", "c3/app_db.py; c3/trip_store.py; c0_7/summary.py", "test_reporting (500 accounts with trips and the summary); harness: 16 simultaneous plans", "P", "500 accounts and 1,000 trips are stored and summarised without failure; the entry task was not run for 500 people at once (D-8: 16 simultaneous plans exceed 3 s).", ["DR-10"]),
    "2.3.4": ("F.2.7", "c0_7/summary.py (pilot_measures)", "test_reporting (measures list says what is not measured)", "P", "Lists each measure of effectiveness and gives a result for the three the product computes; the pilot has not run, results are due 30 June 2027.", ["DR-09"]),
    "2.3.5": ("F.2.1", "c3/route_adapter.py (own position not cached); c1/templates/plan.html (position only on button)", "test_persistent_cache (position never kept)", "P", "Verified by test, not by an inspection of the whole client.", []),
    "2.3.6": ("F.2.0", "c2/accounts.py (delete_user); manage.py (delete-user)", "test_manage; test_accounts", "P", "Per-account deletion exists; the retirement procedure was never run.", ["DR-10"]),
    "2.3.7": ("F.2.7", "c0_7/summary.py (export_approved_aggregates)", "test_reporting (export equals the approved summary, suppressed figures not exported)", "B", "The retirement export of approved aggregates exists; the disposal rehearsal has not been run. The account-level export (c1/auth.py export_page) is a separate feature.", ["DR-09"]),
    "2.3.8": ("F.2.0", "c2/accounts.py (invites); manage.py", "test_accounts; test_manage", "B", "Three shared codes admit many accounts (TR.15).", []),
    "2.4.1": ("F.2.2", "c0_2/published_factors.py; c0_2/load_emission_factors.py; c0_2/select_emission_factor.py", "test_functional_requirements (14)", "P",
              "EPA 2025 factors reviewed 2026-11-09 for drive, bus, walk, bike; scooter and carpool are placeholders; the web app does not read a factor file at run time.", ["DR-06"]),
    "2.4.2": ("F.2.3", "c2/service.py (estimate_emissions); c2/comparison.py", "test_uc1 (480 g reference case); test_functional_requirements (5.5.7); test_routes", "P", "No agreed set of reference cases.", []),
    "2.4.3": ("F.2.3", "c2/service.py; c2/comparison.py; c3/data_adapter.py", "test_uc1 (baseline difference); test_trends", "B", "", []),
    "2.4.4": ("F.2.6", "c1/front_end.py; c1/templates/plan.html; c4/guardrail.py (word 'estimate' required)", "test_uc1; test_c4_guardrail; harness I-01 (page carries 'estimate')", "B", "", []),
    "2.5.1": ("F.2.4", "c0_2/request_weather_forecast.py (coarse query); c3/trip_store.py (keeps place labels)", "test_functional_requirements (5.5.6)", "P", "The weather query is coarse; stored trips keep start and destination labels (TR.10).", ["DR-10"]),
    "2.5.2": ("F.2.0, F.2.4", "c2/accounts.py (record_consent, has_consent); c3/app_db.py (consents table); c1/auth.py (consent_page, sign-up box, gate on confirm and demo)", "test_consent (4: refused without, stored with, audit finds no trip without consent)", "B", "On when the server is started with main_web (ECOCOMMUTE_REQUIRE_CONSENT=1); accounts made by the manage tool are asked on their first trip unless created with --consent.", ["DR-10"]),
    "2.5.3": ("F.2.6", "c1/templates/*.html", "test_accessibility (labels, button and link text, no positive tab index, no mouse-only handlers)", "P", "Automated subset only: no keyboard-only or screen-reader walkthrough has been done.", ["DR-12"]),
}
STATUS = {"B": "Built and tested", "P": "Partly built or partly verified", "N": "Not built", "A": "Analysis only", "U": "Built, not verified"}

# every source module and what it traces to (the inverse index: a module that traces to nothing would be listed as none)
MODULES = {
    "c0_2/load_emission_factors.py": "2.4.1 (F.2.2.1)", "c0_2/select_emission_factor.py": "2.1.3, 2.4.1 (F.2.2.2)", "c0_2/published_factors.py": "2.4.1",
    "c0_2/request_weather_forecast.py": "2.1.4, 2.5.1 (F.2.2.3)", "c0_2/resolve_trip_forecast.py": "2.1.4 (F.2.2.4)",
    "c1/auth.py": "2.1.7, 2.1.8, 2.1.17, 2.2.2, 2.5.2", "c1/front_end.py": "2.1.1, 2.1.3, 2.4.4 (CLI path)", "c1/web_app.py": "2.1.1, 2.1.2, 2.1.11-2.1.14, 2.1.18, 2.2.5",
    "c1/templates (11 files)": "2.1.9, 2.2.5, 2.4.4, 2.5.3", "c2/accounts.py": "2.1.8, 2.1.17, 2.3.8, 2.5.2", "c2/achievements.py": "2.1.6, 2.1.13, 2.1.14, 2.2.5",
    "c2/bus_planner.py": "2.1.15", "c2/comparison.py": "2.1.2, 2.1.11, 2.1.16, 2.4.2", "c2/confirmation.py": "2.1.12, 2.1.14, 2.1.16", "c2/demo_data.py": "2.1.13, 2.2.5 (labelled sample trips that demonstrate the badges and the campus tree; the /demo route itself is DR-13)",
    "c2/plan.py": "2.1.2, 2.1.4, 2.1.11", "c2/recommendation.py": "2.1.4, 2.1.5", "c2/service.py": "2.1.2, 2.1.4, 2.1.5, 2.4.2, 2.4.3",
    "c3/app_db.py": "2.1.7, 2.1.17, 2.3.3, 2.5.2", "c3/data_adapter.py": "2.1.6, 2.4.3 (CLI path)", "c3/dns_cache.py": "2.1.2", "c3/gtfs_store.py": "2.1.15", "c3/keepalive.py": "2.1.2 (built, not started: ADR 0012)",
    "c3/persistent_cache.py": "2.1.18", "c3/route_adapter.py": "2.1.2, 2.1.11, 2.1.18, 2.3.5", "c3/trip_store.py": "2.1.6, 2.1.7, 2.1.12, 2.3.2", "c3/weather_adapter.py": "2.1.4",
    "c4/explainer.py": "2.1.10", "c4/guardrail.py": "2.1.10", "c4/model_client.py": "2.1.10", "interfaces.py": "all (shared types: IO.3, IO.4, IO.5, IO.14, IO.15, IO.23, IO.24)",
    "key_loader.py": "2.1.11, 2.1.18 (routing key)", "main.py": "UC.1 command-line path", "main_web.py": "2.1.1 (starts the web entry)", "manage.py": "2.3.8, 2.3.6", "model_trace.py": "test support: @realizes tags",
    "update_transit.py": "2.1.15", "c0_7/summary.py": "2.2.1, 2.2.3, 2.3.3, 2.3.4, 2.3.7 (UC.2, C.0.7)", "service_check.py": "2.2.4 (OP.2)", "c1/templates/consent.html": "2.5.2", "x1_commuter_sim/commuter_sim.py": "UC.1 simulated actor X.1", "x3_open_meteo_stub/open_meteo_stub.py": "UC.1 stub of X.3 (CLI path)",
}

# ------------------------------------------------------------------------------------------------ interfaces
INTERFACES = [
    ("I-01", "Commuter browser <-> C.1 Web Front End", "HTTP forms and HTML pages (sign-in, form token)", "X.1, C.1", "Nominal: UC.3 plan, choose, done"),
    ("I-02", "C.1 <-> C.2 Application Service", "Python call: plan_commute, confirm_trip returning CommutePlan, Trip", "C.1, C.2", "IO.3 Commute Result and Advice"),
    ("I-03", "C.2 <-> C.0.2 Reference Data (F.2.2)", "Python call: factor set, forecast resolver", "C.2, C.0.2", "IO.14, IO.15, IO.23, IO.24; contracts/api-v1.yaml"),
    ("I-04", "C.3 <-> X.3 Open-Meteo", "HTTPS GET, JSON", "C.3, X.3", "IO.4 Weather Request, IO.5 Weather Forecast Data"),
    ("I-05", "C.3 <-> X.6 Route Service (HeiGIT OpenRouteService)", "HTTPS GET and POST, GeoJSON; key", "C.3, X.6", "Route Request, Route Options"),
    ("I-06", "C.3 <-> TCAT schedule store (X.7 feed)", "GTFS zip imported to a local SQLite file", "C.3, X.7", "Transit Feed File, Bus Schedule Index"),
    ("I-07", "C.2 <-> C.4 Explanation Model", "Python call: explain_recommendation_outcome returning Outcome", "C.2, C.4", "Explanation (Recommendation.reason, reason_source)"),
    ("I-08", "C.4 <-> X.8 local language model (Ollama, qwen2.5:1.5b)", "HTTP POST /api/generate on loopback, JSON", "C.4, X.8", "Explanation Prompt, Model Reply"),
    ("I-09", "C.1, C.2 <-> C.3 account and trip database", "SQLite file via sqlite3", "C.1, C.2, C.3", "Account Record, Trip Record"),
]
# highest-risk interface and why, from the team's own measurements
HIGHEST_RISK = "I-05"  # highest sum of register levels (interface_exposure(), below); I-08 is second

# ------------------------------------------------------------------------------------------------ defects
# id, found when / how, what, root cause class, why that class, where it points back to, fix, verification, status
DEFECTS = [
    ("D-1", "IS.1, first live call to the model (2026-12-01)",
     "The first explanation after the model server starts is never the model's: loading the model took longer than the 2 s budget (Ollama answered 499 after 2.28 s, 'client connection closed before llama-server finished loading'), and the 60 s circuit breaker then kept the model unused. Load time measured later: 1.8 s with the file cached, 58 s after two interrupted loads; ADR 0011 had measured 44.7 s.",
     "Interface specification", "The contract fixed a 2 s reply time but said nothing about who warms the model or what the first call may take.", "Chapter 7 interface contract; ADR 0011",
     "explainer.warm_model() runs at start-up on its own thread with a 120 s timeout; the start-up banner says whether it is ready (ADR 0013).", "tests/test_integration_ch13.py::TestWarmUp (3); live: model answers from the first plan after warm-up", "Fixed"),
    ("D-2", "IS.6, primary use case over HTTP",
     "The page showed the same sentence with the model switched on and off, so nobody (grader or team) could tell which one wrote it. Recommendation had no field for who wrote the text.",
     "Interface specification", "The Recommendation contract carried the text but not its provenance, which an AI-enabled interface needs.", "Chapter 7 contract; Chapter 12 guardrail",
     "Recommendation.reason_source ('template', 'model', 'template-fallback') and a data-explainer attribute on the page, with a line saying the wording was checked (ADR 0013).", "tests/test_integration_ch13.py::TestWhoWroteTheExplanation (3), TestPage; harness records the source of every plan", "Fixed"),
    ("D-3", "IS.3/IS.4, routing check with a key present (2026-12-01)",
     "Every route was a labelled estimate although a key was set. The routing provider retired api.openrouteservice.org on 2026-11-24 (HTTP 410 'Deprecated HeiGIT API URL'); directions now live under api.heigit.org/openrouteservice and the geocoder under api.heigit.org/pelias/v1. One existing test also hard-coded the old geocoder path.",
     "Interface specification", "The interface to X.6 pinned a host and a path as constants. ADR 0003 recorded the announced move and TR.11 named 'host change', but the contract had no version or monitoring for it.", "Chapter 7 contract; Chapter 12 risk TR.11 (it happened)",
     "New default hosts, geocode_base() with override variables, name-cache host list updated, test made path-agnostic (ADR 0013); the fallback to labelled estimates worked as designed while the host was dead.", "tests/test_integration_ch13.py::TestRoutingHostMove (3); live: directions 0.48 s, geocoder answers, 3 routes labelled OpenRouteService", "Fixed"),
    ("D-4", "Clean-machine audit of the build",
     "requirements.txt said Flask>=3.0,<4 and tzdata>=2024.1; a new virtual environment resolved Werkzeug 3.1.9, tzdata 2026.6 and so on at install time, so the build was not reproducible.",
     "Requirements", "No requirement or acceptance criterion asked for a reproducible build; risk TR.21 listed 'pin versions' as open and nothing turned it into work.", "Chapters 3 to 5 (acceptance criteria, CI); Chapter 12 TR.21",
     "Every package pinned to the versions that passed this chapter's tests; the pinned set installed in a fresh environment and the suite run there.", "pip freeze in the clean environment equals requirements.txt; 514 tests pass", "Fixed"),
    ("D-5", "Clean-machine audit of the documentation",
     "The README said 386 tests (474 existed, 514 now), listed the language-model explanation as still open, gave no way to start the model; environment.md said the local model was 'not set up yet' and CI 'not set up yet'.",
     "Code (documentation)", "Documentation was not updated with the code that made it false. It is a code-side defect, not a wrong specification.", "Chapters 11 and 12 builds",
     "README, environment.md and docs/ch13/README.md rewritten from what was run.", "Followed on a clean copy: install, seed, start, demonstration script", "Fixed"),
    ("D-6", "Preparing the no-key run",
     "A 'no routing key' run on the developer machine cannot be made: the key loader falls back to a .env file and the Windows user environment, so the key leaks into a run meant to show the labelled-estimate path. Found by reading the loader while preparing the grader-without-key run.",
     "Code", "The loader was written for convenience; nothing asked for a way to switch the key off.", "Chapter 5 implementation",
     "ECOCOMMUTE_NO_ORS=1 skips every lookup (ADR 0013).", "tests/test_key_loader.py (opt-out test); no-key run records labelled estimates", "Fixed"),
    ("D-7", "Clean clone test run",
     "474 tests ran with 5 skipped: the bus-index tests skip when data/tcat/tcat.sqlite is absent, which is always true on CI and on a grader's machine until update_transit runs. A broken bus path would not turn CI red.",
     "Requirements", "Acceptance for 2.1.15 needs the real feed, which cannot be committed (terms unknown, TR.13); the verification method did not say how a build machine gets it.", "Chapter 3 acceptance criteria",
     "Recorded; the demonstration script builds the index first so the skips run (0 skipped here). CI still skips them.", "Local: 514 passed, 0 skipped after update_transit", "Open"),
    ("D-8", "IS.8, volume test",
     "With 16 simultaneous plans, the slowest were answered after more than 3 s (requirement 3.4.2.1): the web server has 8 threads and the local model answers one request at a time (about 0.18 s each).",
     "Requirements", "No requirement states how many Commuters use the product at once, so neither the server size nor the model's one-at-a-time behaviour was ever tested against a number.", "Chapter 3 (stakeholder requirements), Chapter 10 (workload assumption)",
     "Recorded with the measured limit. The pilot size per hour is unknown, so no number is promised.", "harness load test (8 simultaneous inside 3 s; 16 not)", "Open"),
]
# classes, in the manual's three
DEFECT_CLASSES = ["Code", "Interface specification", "Requirements"]


def defect_class(d):
    return "Code" if d[3].startswith("Code") else d[3]


# ------------------------------------------------------------------------------------------------ divergence records
# id, title, why the build changed, what is stale (model entities, model 11.5 numbers), consistent with trace rows, ADR
DIVERGENCES = [
    ("DR-01", "Plan-first web flow replaced the typed-trip entry as the primary path",
     "Commuters compare every way between two places and then confirm the one they took; a typed distance form was judged slower and was removed (ADR 0002, prompt-log entry 013). The modeled UC.1 path survives only as the command-line walking skeleton.",
     "UC.1.2 Present Entry Fields; UC.1.3 Enter Trip Details; UC.1.4 Submit Commute; input/outputs Entry Form, Entry Request, Commute Request; F.2.1 Collect Commute Entries; the measure of requirement 2.1.1 (a 30 s entry task)", ["2.1.1"], "0002, 0004"),
    ("DR-02", "C.4 is a guarded optional model over an authoritative template",
     "A 1.5-billion-parameter model got 20 of 40 explanations wrong in Chapter 11, so it may only rephrase; the template stays the author of record and the guardrail decides what is shown (ADR 0011).",
     "C.4 Explanation Model (description); UC.1.11 and UC.3.5 (performer text); requirement 2.1.10 (validation); risks TR.4, TR.17, TR.18, TR.20 (now controlled)", ["2.1.10"], "0011"),
    ("DR-03", "The local language-model server is an external system the model never showed",
     "C.4 depends on a model server on the same machine (Ollama with qwen2.5:1.5b). It was missing from the context, the interface inventory and the risk cross-references. Model 11.6 adds it as X.8.",
     "Context diagram and interface inventory; X.5 Hosting Provider (does not host the model); risks TR.19 and TR.21 (cross-references)", ["2.1.10"], "0011, 0013"),
    ("DR-04", "Feasibility inputs changed from not-feasible modes to owned vehicles and time limits",
     "Students are assumed to own no bike or scooter; ticking a vehicle offers it, and walk and wheeled time limits replaced the typed bus time and extra-minutes boxes (ADR 0006).",
     "Input/output Commuter Consent and Settings (IO.2); requirement 2.1.5 wording; the inputs of UC.1.10 Evaluate Feasible Alternatives and F.2.5", ["2.1.5"], "0006"),
    ("DR-05", "Weather is the current condition at the start place",
     "The web path calls weather_adapter.current_weather; F.2.2.3 builds the query for the trip time but is not on that path.",
     "Input/outputs Weather Request (IO.4) and Weather Forecast Data (IO.5); UC.1.6 and UC.1.7 (forecast for the trip time); F.2.2.3 and C.0.2.3 Weather Client Module (not on the web path); requirement 5.4.3", ["2.1.4"], "0004, 0010"),
    ("DR-06", "Emission factors are compiled in; scooter and carpool are placeholders",
     "published_factors.py holds the reviewed EPA 2025 values; the web app does not read a reviewed file at run time, and the EPA table has no scooter or carpool row.",
     "F.2.2.1 Load Emission Factors and C.0.2.1 Factor Import Module (not on the web path); input/output Reviewed Emission Factors (IO.6); X.4 Emission Factor Publisher and F.5 Publish Emission Factors (no ingestion happens); requirement 2.4.1", ["2.1.16", "2.4.1"], "0010"),
    ("DR-07", "The plan path calls the services concurrently with a name cache",
     "Chapter 11 selected alternative D from five; the build changed from sequential dispatch (ADR 0012).",
     "Scenario SIM.1 and its actions t.1.1 to t.1.18 (describe the as-built sequential path); alternative AL.A (as built, now superseded by AL.D); decision DEC.1 (status: built)", ["2.1.2"], "0012"),
    ("DR-08", "The routing provider moved hosts and the geocoder changed path",
     "api.openrouteservice.org was retired on 2026-11-24 (HTTP 410). Directions and place search were moved to api.heigit.org (integration defect D-3).",
     "X.6 Route Service (host and interface description); input/outputs Route Request and Route Options; requirement 5.5.3 evidence; risk TR.11 (the host change happened)", ["2.1.11", "2.1.18"], "0003, 0013"),
    ("DR-09", "Institutional reporting is built as a module without an administrator interface; pilot results are not available",
     "The pilot has not run and no administrator page or role exists. src/c0_7_reporting computes the participation summary with small-group suppression, the retirement export and the list of pilot measures; it is called from code and tests only. UC.2 is therefore a partly built secondary use case.",
     "UC.2 Provide Approved Aggregate Summary; F.2.7 Summarize Pilot Results; C.0.7 Reporting Subsystem; X.2 Pilot Administrator (no interface); OP.3 Evaluate Pilot Performance; requirements 2.2.1, 2.2.3, 2.3.4, 2.3.7 (and 2.3.2 and 2.2.2 in part)", ["2.2.1", "2.2.2", "2.2.3", "2.3.2", "2.3.4", "2.3.7"], "0014, 0015"),
    ("DR-10", "Operations and coarse location are not built as modeled; consent now is",
     "The product runs on a team computer, not a hosted service; stored trips keep place labels finer than a coarse area (TR.10). Consent is recorded and enforced before a trip is stored (ADR 0015); the availability tool exists but no pilot month has been measured.",
     "X.5 Hosting Provider and F.6 Provide Hosting Service (not used); F.2.0 Operate Service; OP.1 Protect Personal Data and Consent (built for consent only); OP.2 Operate Service; OP.4 Retire Service; requirements 2.2.4, 2.3.3, 2.3.6, 2.5.1, 2.5.2", ["2.2.4", "2.3.3", "2.3.6", "2.5.1", "2.5.2"], "0009, 0014, 0015"),
    ("DR-11", "Weekly and monthly totals are not windowed",
     "update_trends sums every stored trip (prompt-log entry 009).",
     "UC.1.9 Update Trends and Compare Baseline (windows); F.2.4 Manage Commute Records (weekly and monthly outputs); requirement 2.1.6", ["2.1.6"], "0014"),
    ("DR-12", "Accessibility is checked by an automated subset only",
     "The pages carry a language, a title, one main landmark, labelled fields and alternative text, and a test checks that on seven pages. No conformance audit or assistive-technology walkthrough was made, so the requirements are partly verified.",
     "Requirements 2.1.9 and 2.5.3 (status: partly verified); need 1.5.3 Verify accessibility before the pilot", ["2.1.9", "2.5.3"], "0014"),
    ("DR-13", "Two web routes trace to no use case",
     "/demo loads labelled sample trips and /reset clears an account's trips; neither is a modeled step (docs/route-table.md).",
     "UC.3 (no step for loading sample data or clearing trips); UC.4.5 (log-out and data export only loosely covered)", [], "0014"),
]

# stubbed or unbuilt use cases, to be marked in the model (11.6)
STUBS = [
    ("UC.2", "Provide Approved Aggregate Summary", "partly built: summary and small-group suppression in src/c0_7_reporting; no administrator page or role"),
    ("F.2.7", "Summarize Pilot Results", "partly built: summary, measures list and retirement export in code; no administrator interface"),
    ("C.0.7", "Reporting Subsystem", "partly built as src/c0_7_reporting (called from code and tests only)"),
    ("OP.3", "Evaluate Pilot Performance", "stub: the measures list exists, the pilot has not run"),
    ("OP.4", "Retire Service", "partly built: export of approved aggregates; the disposal and deletion rehearsal has not been run"),
    ("UC.1", "Review Commute Impact and Feasible Alternative", "command-line walking skeleton only, with stub participants X.1 simulation and X.3 stub"),
]

# ------------------------------------------------------------------------------------------------ acquisitions
# element, decision, source, pinned version, terms (verified how and when), acceptance
ACQUISITIONS = [
    ("Python runtime", "Reuse", "python.org (Python Software Foundation)", "3.12.10 (CI uses 3.12)", "PSF licence; no cost; no data leaves the machine", "Version printed by the harness; CI runs 3.12"),
    ("Flask", "Reuse", "PyPI (Pallets)", "3.1.3", "BSD-3-Clause (read from package metadata, 2026-12-01)", "Pinned in requirements.txt; 514 tests pass on the pinned set"),
    ("Werkzeug, Jinja2, itsdangerous, click, blinker, MarkupSafe", "Reuse (Flask dependencies)", "PyPI (Pallets and others)", "3.1.9, 3.1.6, 2.2.0, 8.5.1, 1.9.0, 3.0.4", "BSD-3-Clause; Jinja2 and itsdangerous BSD; blinker MIT (package metadata, 2026-12-01)", "Pinned; pip freeze of a fresh environment equals the file"),
    ("waitress", "Reuse", "PyPI (Pylons)", "3.0.2", "Zope Public License 2.1 (package metadata)", "Server starts and serves 16 simultaneous requests (harness)"),
    ("tzdata", "Reuse (Windows only)", "PyPI (python/tzdata)", "2026.6", "Apache-2.0 (package metadata)", "Bus planner uses Ithaca time; test_transit"),
    ("Ollama", "Reuse (enabling system for C.4)", "ollama.com installer, Authenticode signature valid, 1.95 GB, downloaded 2026-12-01", "0.40.19", "MIT licence (LICENSE file read on GitHub, 2026-12-01); runs offline; no account", "ollama --version; server answers /api/tags and /api/generate (harness preflight)"),
    ("qwen2.5:1.5b language model", "Reuse (not trained or fine-tuned by the team)", "Ollama library, Qwen team (Alibaba Cloud)", "digest 65ec06548149, 986 MB, Q4_K_M", "Apache License 2.0 (shown on the Ollama library page, read 2026-12-01 and on 2026-11-22 in ADR 0011); no cost; prompts stay on the loopback host", "40 real replies checked by the guardrail (IS.1); output is never shown unchecked"),
    ("Open-Meteo forecast API", "Buy: free tier (no key)", "api.open-meteo.com (Open-Meteo)", "no version offered: the service is unversioned; the run records the response time and the model name; terms read 2026-12-01", "Free for non-commercial use (private or non-profit apps, educational use, public research) with no subscription or advertising, under 10,000 calls a day, 5,000 an hour, 600 a minute; data CC BY 4.0, credited on the plan page; request logs with coordinates kept 90 days; Swiss law (terms page read 2026-12-02 by the assistant through a fetch tool, not yet by a named team member); only the start place is sent", "10 live calls per run, median 20 ms; deadline 1.0 s; failure path tested"),
    ("HeiGIT OpenRouteService (directions and place search)", "Buy: free tier (key)", "api.heigit.org (HeiGIT); old host retired 2026-11-24", "directions /v2 under /openrouteservice; geocoder /pelias/v1", "Free plan with a per-minute and daily quota; terms confirmed by Luyu Chen (team report of 2026-12-02; the assistant could not read the provider's page); start and destination coordinates are sent to the provider; key kept out of git", "Live directions and geocoder re-checked after the move; labelled estimates when absent"),
    ("TCAT GTFS schedule", "Reuse external data", "s3.amazonaws.com/tcat-gtfs (Tompkins Consolidated Area Transit)", "feed version 20260922, service to 2026-12-19", "Terms checked by Luyu Chen (team report of 2026-12-02); the assistant found none (TR.13); the feed is not committed; each machine downloads its own (1.5 MB)", "update_transit validates and prints the counts; 5 transit tests need the index"),
    ("EPA GHG Emission Factors Hub", "Reuse external data", "US EPA, January 2025 edition, Tables 10 and 11", "epa-hub-2025-01", "US federal publication, no restriction recorded; tailpipe only", "Reviewed by Yinping Yin on 2026-11-09 (docs/factor-review.md)"),
    ("Leaflet and OpenStreetMap tiles", "Reuse (browser side)", "cdnjs.cloudflare.com; tile.openstreetmap.org", "Leaflet 1.9.4", "BSD-2-Clause; OpenStreetMap tile policy read 2026-12-02 by the assistant: tiles fetched by the visitor's browser only for the viewport, no bulk download or pre-fetch, attribution shown on the map (it is), no SLA, access may be blocked if usage harms the service", "The page works without them (map card hidden)"),
    ("SQLite", "Reuse", "Python standard library", "SQLite 3.49.1 (sqlite3.sqlite_version, bundled with Python 3.12.10)", "Public domain", "Account and trip tests"),
    ("Claude Code (Claude Sonnet 5.5) as coding assistant", "Buy: subscription service", "Anthropic (Claude desktop app)", "model claude-sonnet-5-5", "Account terms of the user; project text is sent to the service; every assisted change logged in docs/prompt-log.md", "Output reviewed, tested and logged; see Section 3"),
    ("Innoslate", "Buy: course licence", "SPEC Innovations", "course project 'EcoCommute'", "Course licence; the assistant cannot sign in, so models are exported as XML and imported by the team", "Intelligence run on each imported version"),
    ("GitHub and GitHub Actions", "Buy: free tier", "github.com/sysen5151-fall2026/TEAM-6", "workflow tests.yml on Python 3.12", "Course organisation; no secrets in the repository", "CI runs the suite on every push"),
]

# ------------------------------------------------------------------------------------------------ integration sequence
# step id, name, assets (mechanisms), inputs (triggers), outputs, interfaces exercised, what is stubbed at this step
SEQUENCE = [
    ("INT.1", "Exercise the route service", ["C.3", "X.6"], ["Trip Places"], ["Route Request", "Route Options"], "I-05", "Everything else stubbed; fixed pairs of places; run with and without a key"),
    ("INT.2", "Exercise the model boundary", ["C.4", "X.8"], ["Calculated Comparison"], ["Explanation Prompt", "Model Reply", "Checked Explanation"], "I-07, I-08", "Everything else stubbed; the comparison is a fixed corpus of 40 calculated rows"),
    ("INT.3", "Add the data stores", ["C.3", "X.7"], ["Transit Feed File"], ["Bus Schedule Index", "Account Record"], "I-06, I-09", "Weather and the web layer still absent"),
    ("INT.4", "Add reference data", ["C.0.2", "X.3"], ["Checked Explanation"], ["Weather Query", "Weather Forecast Data", "Emission Factor Record"], "I-03, I-04", "The web layer still absent"),
    ("INT.5", "Add the plan thread", ["C.2"], ["Route Options", "Emission Factor Record", "Bus Schedule Index"], ["Commute Plan"], "I-02", "Front end absent (called in process)"),
    ("INT.6", "Add the front end", ["C.1"], ["Commute Plan"], ["Plan Page"], "I-01", "A script stands for the browser"),
    ("INT.7", "Run the use case end to end", ["X.1", "C.1", "C.2", "C.3", "C.4", "X.8"], ["Plan Page"], ["Trip Record"], "I-01 to I-09", "Nothing stubbed on the primary path"),
    ("INT.8", "Contain a wrong reply", ["X.8", "C.4", "C.1"], ["Trip Record"], ["Wrong Model Reply", "Contained Explanation"], "I-08, I-07, I-01", "X.8 is a scripted server that returns well-formed wrong text"),
    ("INT.9", "Apply simultaneous load", ["X.1", "C.1", "C.4", "X.8"], ["Contained Explanation"], ["Load Result"], "I-01, I-08", "Eight and sixteen simultaneous browsers"),
]

# ------------------------------------------------------------------------------------------------ contributions
TEAM = [
    ("Luyu Chen", "Project Manager and Integration Lead", "Integration strategy and sequence; ran and reviewed the integrated build; interface verification and the containment check; defect log and root-cause reading; runnable-build steps; integration of the report."),
    ("Mingjie Fang", "Quality, Risk and Documentation Lead", "Defect classification and distribution reading; link to the risk register (TR.4, TR.11, TR.21); assessment-criteria check; review of the prompt-log summary."),
    ("Karen Li", "Product and Stakeholder Lead", "Consolidated traceability table (needs and requirements columns); stubbed use cases and status wording; demonstration script as a grader would follow it."),
    ("Yinping Yin", "Sustainability Data and Analysis Lead", "Acquisition and supply table (terms of use, data handling, versions); emission-factor and data-source acceptance; review of the measurements."),
    ("Yiyang Zou", "Technical Architecture Lead", "Action diagram of the integration sequence and model 11.6 import; divergence records and the stale model entities; interface and I-squared consistency."),
]


# ------------------------------------------------------------------------------------------------ prompt log analysis
FULL = {"Luyu": "Luyu Chen", "Mingjie": "Mingjie Fang", "Karen": "Karen Li", "Yinping": "Yinping Yin", "Yiyang": "Yiyang Zou"}


def parse_log():
    text = open(os.path.join(ROOT, "docs", "prompt-log.md"), encoding="utf-8").read()
    out = []
    for block in re.split(r"\n## Entry ", text)[1:]:
        m = re.match(r"(\d{3}) - (\d{4}-\d\d-\d\d) - (.*)", block)
        if not m:
            continue
        review = re.search(r"\| Human review \| (.*?) \|\n", block, re.S)
        review = review.group(1) if review else ""
        who = re.search(r"Reviewer(?: name)?(?: and date)?: (\w+), (\d{4}-\d\d-\d\d)", review)
        req = re.search(r"\| Requested by(?: / branch)? \| ([^|/]*?)\s*(?:/|\|)", block)
        out.append({"n": m.group(1), "date": m.group(2), "title": m.group(3).strip(), "review": review,
                    "reviewer": FULL.get(who.group(1), who.group(1)) if who else "", "rdate": who.group(2) if who else "",
                    "requester": re.sub(r"\s*\(.*\)", "", req.group(1)).strip() if req else ""})
    return out


# chapter of the manual each entry belongs to (the log itself has no chapter field; this is the team's reading of the dates and titles)
CHAPTER = {"001": "2, 3", "002": "3", "003": "3", "004": "3", "005": "4, 5", "006": "4, 5", "007": "6, 7"}
for _n in range(8, 26):
    CHAPTER["%03d" % _n] = "5 to 7 (web build)"
CHAPTER.update({"026": "8, 9", "027": "8, 9", "028": "10", "029": "11, 12", "030": "13"})

# reviewers a human named in the log, read from the Human review field (not from memory)
NAMED_REVIEWERS = {e["n"]: "%s, %s" % (e["reviewer"], e["rdate"]) for e in parse_log() if e["reviewer"]}

# entries whose generated output was found wrong or incomplete after the fact, read from each entry's own text, and who or what found it
CORRECTED = [
    ("003", "An external review of the submission", "External reviewer's comments; adopted in part"),
    ("009", "Cumulative difference multiplied the latest baseline by the trip count (noted in entry 008)", "Tests that fail on the old code (-1152 instead of 384)"),
    ("016", "Two Intelligence errors in generated model 10.9", "Team imported the file and reported the dashboard"),
    ("023", "A faster HTTP helper sent a header that made every route answer 406", "Live check; mocked tests did not show it"),
    ("024", "An empty form token matched an empty session token; a failed invite attempt was rolled back", "Testing against a fresh database"),
    ("025", "Model 11.0 first import: three errors, then one, then the timeline cause", "Team imports and the Fix dialog"),
    ("029", "The first guardrail passed reversed comparisons; the keep-alive held one connection where a plan needs three", "A person read 40 recorded outputs; live measurement"),
    ("005", "Generated XML needed renumbering and added satisfies links", "Team re-import; patch recorded"),
]

# git commits (2026-09-09 to 2026-12-01) that touch a topic with no prompt-log entry: read from `git log`
LOG_GAPS = [
    ("Chapter 1 (2026-09-09 to 2026-09-10)", "Seven commits by Yiyang Zou migrate and update the starter files and the README; no entry exists. The log begins on 2026-10-05."),
    ("2026-10-06", "Four commits add a click-through demo deck (language switch, pixel font, short mode); no entry exists. Whether an assistant wrote it is not recorded."),
    ("2026-10-28 to 2026-10-29", "Five commits for the rebuilt home page, SVG badges, phone layout and avatars, and a dark-mode fix have no entry (branches feat/badge-svg-icons, feat/phone-polish-avatars)."),
    ("2026-12-01", "The Milestone Check 2 materials and the product presentation were committed with no entry."),
]
ASSUMPTIONS = [
    # (entry, assumption, disposition)  P = promoted into a requirement, R = remained an assumption, S = superseded
    ("005", "3 s display time", "P", "Requirement 2.1.2 and system requirement 3.4.2.1; still marked 'to confirm' with the sponsor"),
    ("005", "Minimum aggregate group size 5", "P", "Requirement 2.2.3 (built in C.0.7; the sponsor must confirm the value)"),
    ("011", "Rain 0.1 mm, freezing 0 C, wind 40 km/h thresholds", "R", "Constants in recommendation.py, ADR 0004; not safety guidance"),
    ("011", "10 extra minutes allowed for a slower way", "S", "Replaced by the 30 and 45 minute limits (entry 021)"),
    ("012", "22 kg per tree and the badge thresholds", "R", "Still unsourced (risk TR.12); requirement 2.2.5 uses 'the next tree' without the figure"),
    ("015", "Two trips a day and 50 km count toward badges", "P", "Requirement 2.1.14 statement"),
    ("021", "Walk 30 min and wheeled 45 min limits; scooter 20 g per km", "R", "Constants; scooter factor is a labelled placeholder (O-2)"),
    ("022", "Walking speed, 900 m reach to a stop, one minute of slack", "R", "Constants in bus_planner.py, ADR 0007"),
    ("023", "2 to 8 people in a carpool", "P", "Requirement 2.1.16"),
    ("023", "One hour option window, 25 km radius, 150 ms delay", "R", "Constants in the route adapter and page script"),
    ("025", "No vehicle owned by default", "P", "Requirement 2.1.16"),
    ("025", "90 percent suggestion hit rate", "P", "Requirement 2.1.18 (measure not run)"),
    ("025", "Five wrong passwords lock a name for 15 minutes", "P", "System requirements 3.3.1.15 and 3.4.5.6 (model 11.0)"),
    ("026", "Cost, time and availability budgets; the complexity score used to choose F.2.2", "R", "Educated guesses in the Chapter 8-9 report"),
    ("028", "Human-action durations of the simulation", "R", "Written down before measuring; never timed with people"),
    ("029", "Importance ratings, risk ratings, $75 an hour", "R", "The team's own judgments, confirmed 2026-11-22"),
]


# ------------------------------------------------------------------------------------------------ how each confirmation was made
# The harness asserts some confirmations on live measurements and records others with a fixed True and an explanation
# (read from run_integration.py: record(..., True, ...)). Those rest on code inspection and the existing automated tests, not on a
# measurement of this run, and the report says so.
INSPECTED = {("I-06", "responsibility"), ("I-09", "timing_and_volume"), ("I-09", "responsibility"), ("I-08", "responsibility"),
             ("I-07", "error_and_absence"), ("I-07", "responsibility"), ("I-04", "responsibility"), ("I-03", "error_and_absence"),
             ("I-03", "timing_and_volume"), ("I-03", "responsibility"), ("I-05", "error_and_absence"), ("I-05", "responsibility"),
             ("I-02", "error_and_absence"), ("I-02", "responsibility"), ("I-01", "responsibility")}


def method(interface, check):
    return "code inspection and existing tests (stated, not asserted by the run)" if (interface, check) in INSPECTED else "asserted by the harness on live behaviour"


# acceptance measures of requirements marked B that have not been run (dagger in the traceability table)
ACC_OPEN = {"2.1.2": "16 simultaneous plans exceed 3 s (D-8)", "2.1.3": "inspection of 50 displayed results not done",
            "2.1.10": "50-explanation inspection not done", "2.1.15": "feed terms unknown; 5 tests skip on CI (D-7)",
            "2.1.18": "90% suggestion target not measured", "2.4.2": "no agreed set of reference cases"}

WHY = {
    "Python runtime": "Reason not recorded in an ADR (ADR 0001 sets the toolchain); the team to confirm.",
    "Flask": "Reasoning in ADR 0002.",
    "Werkzeug, Jinja2, itsdangerous, click, blinker, MarkupSafe": "Flask's own dependencies; not chosen separately.",
    "waitress": "Reason not recorded in an ADR; the team to confirm. Used because the load test needs 8 request threads.",
    "tzdata": "Windows has no time-zone database and the bus planner needs Ithaca local time (found in the transit work, ADR 0007).",
    "Ollama": "Reasoning in ADR 0011 (a callable local model, Lab Manual 7.9).",
    "qwen2.5:1.5b language model": "Reasoning and the 40-output spike in ADR 0011; training or tuning a model was not attempted.",
    "Open-Meteo forecast API": "Reasoning in ADR 0004.",
    "HeiGIT OpenRouteService (directions and place search)": "Reasoning in ADR 0003.",
    "TCAT GTFS schedule": "Reasoning in ADR 0007.",
    "EPA GHG Emission Factors Hub": "Reasoning in docs/factor-review.md.",
    "Leaflet and OpenStreetMap tiles": "Reason not recorded in an ADR; the team to confirm.",
    "SQLite": "Reasoning in ADR 0009.",
    "Claude Code (Claude Sonnet 5.5) as coding assistant": "Team's choice; every use is in docs/prompt-log.md.",
    "Innoslate": "Required by the course.",
    "GitHub and GitHub Actions": "Required by the course.",
}


# ------------------------------------------------------------------------------------------------ I-squared and contract references
# interface -> (row component, column component, contract or specification the verification is traced to)
INTERFACE_CELLS = {
    "I-01": ("X.1", "C.1", "docs/route-table.md (routes, forms); docs/ch13/rest-api.md (JSON endpoints); contract of the form token in c1/auth.py"),
    "I-02": ("C.1", "C.2", "src/interfaces.py (CommutePlan, Trip, Recommendation); docs/context.md interface inventory"),
    "I-03": ("C.2", "C.0.2", "contracts/api-v1.yaml: /internal/load-emission-factors, /internal/select-emission-factor, /internal/request-weather-forecast, /internal/resolve-trip-forecast; ADR 0010"),
    "I-04": ("C.3", "X.3", "contracts/api-v1.yaml /internal/request-weather-forecast (the query); Open-Meteo response fields read in c3/weather_adapter.py; requirement 5.4.4 (1.0 s)"),
    "I-05": ("C.3", "X.6", "ADR 0003 (provider, fallback, host move in ADR 0013); RouteOption in src/interfaces.py; requirement 5.5.3"),
    "I-06": ("C.3", "X.7", "ADR 0007 (GTFS import, index schema in c3/gtfs_store.py); feed version recorded by update_transit"),
    "I-07": ("C.2", "C.4", "src/c4_explanation_model/explainer.py (explain_recommendation_outcome: Outcome with source); Recommendation.reason_source; ADR 0011, ADR 0013"),
    "I-08": ("C.4", "X.8", "src/c4_explanation_model/model_client.py header (2 s timeout, loopback only, reply shape); guardrail.py check_explanation; ADR 0011; model 11.6 conduit I-08"),
    "I-09": ("C.2", "C.3", "src/c3_data_adapter/app_db.py SCHEMA (accounts, trips, consents); ADR 0009"),
}
I2_ORDER = ["X.1", "C.1", "C.2", "C.0.2", "C.3", "C.4", "X.3", "X.6", "X.7", "X.8"]

# which register risks bear on which interface (the team's reading of the 'Model cross-reference' column of docs/risks.md)
RISK_INTERFACES = {
    "TR.16": ["I-04", "I-05"], "TR.11": ["I-05"], "TR.13": ["I-06"], "TR.15": ["I-01"], "TR.10": ["I-09", "I-05"],
    "TR.4": ["I-07", "I-08"], "TR.21": ["I-08", "I-05", "I-06"], "TR.19": ["I-08", "I-04", "I-05"], "TR.14": ["I-09"],
    "TR.1": ["I-03"], "TR.20": ["I-08"], "TR.17": ["I-08"], "TR.18": ["I-07", "I-08"],
}


def register_levels():
    text = open(os.path.join(ROOT, "docs", "risks.md"), encoding="utf-8").read()
    out = {}
    for m in re.finditer(r"^\| (TR\.\d+) \| (.*?) \| (?:AI)? ?\| .*? \| .*? \| (\d) \| (\d) \| (\d) \| (\d) \| ([\d.]+) \| ([\d.]+) ", text, re.M):
        out[m.group(1)] = (m.group(2), float(m.group(8)))
    return out


def interface_exposure(exclude=()):
    """interface -> (sum of the register levels of the risks that bear on it, [risk ids]), highest first"""
    lv = register_levels()
    rows = {i[0]: [0.0, []] for i in INTERFACES}
    for rid, ifs in RISK_INTERFACES.items():
        if rid in lv and rid not in exclude:
            for i in ifs:
                rows[i][0] += lv[rid][1]
                rows[i][1].append(rid)
    return sorted(((k, round(v[0], 2), v[1]) for k, v in rows.items()), key=lambda r: -r[1])


# earlier chapter or process each defect implicates
DEFECT_CHAPTERS = {
    "D-1": ("Chapter 7 (interface contract); Chapter 11 (the 44.7 s load time of ADR 0011 never reached the contract)", "Interface contract"),
    "D-2": ("Chapter 7 (interface contract); Chapter 12 (provenance of AI output as a guardrail)", "Interface contract"),
    "D-3": ("Chapter 7 (pinned host in the contract); Chapter 12 (TR.11 named the host change, no one owned the check)", "Interface contract"),
    "D-4": ("Chapters 3 to 5 (no reproducibility requirement); Chapter 12 (TR.21 'pin versions' stayed open)", "Requirements and risk follow-through"),
    "D-5": ("Build and documentation process (documents not updated with the code)", "Documentation process"),
    "D-6": ("Chapter 5 (implementation convenience, no opt-out)", "Implementation"),
    "D-7": ("Chapter 3 (acceptance for 2.1.15 needs data CI cannot have)", "Requirements and risk follow-through"),
    "D-8": ("Chapter 3 (no concurrency requirement); Chapter 10 (workload assumption)", "Requirements and risk follow-through"),
}
