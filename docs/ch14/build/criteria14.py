"""Chapter 14 verification plan: the two selected needs, the eight verification requirements, their methods, their success
criteria, and the verification activities (test cases). THIS FILE IS THE PRE-REGISTRATION.

It was written, and its SHA-256 recorded in docs/ch14/data/criteria_freeze.json, BEFORE any Chapter 14 measurement was run.
The harness (docs/ch14/verify/run_verification.py) reads every threshold from here and writes the hash it saw next to its
results; the report prints both hashes. If a threshold is edited after the results exist, the two hashes differ and the report
says so. Requirements themselves (SPEC.md and the Innoslate model) are not edited by this chapter.

Statistic used throughout for "a proportion of trials inside a limit": the one-sided 95 percent exact (Clopper-Pearson) lower
confidence bound on the probability P that a trial meets the limit. A proportion is a better fit than a mean because each
requirement is a limit that every trial must meet, not an average.
"""

# --------------------------------------------------------------------------- thresholds the harness reads
CONFIDENCE = 0.95                 # one-sided
LB_PRODUCT = 0.90                 # lower bound on P(trial meets limit) for tests on the operating product
LB_SIMULATION = 0.95              # lower bound for Monte Carlo (1000 cheap runs, so the bar is higher)
RESPONSE_LIMIT_S = 3.0            # requirement 3.4.2.1
REFDATA_LIMIT_S = 1.2             # requirement 5.5.3
N_SEQUENTIAL = 100                # plans, one user at a time
N_ROUNDS = 5                      # rounds of simultaneous plans
USERS_PEAK = 8                    # 8 users at once, 5 rounds = 40 trials
USERS_STRESS = 16                 # 16 users at once, 5 rounds = 80 trials
N_PAGES_LIVE = 50                 # SPEC.md acceptance of 2.1.3: random sample of 50 displayed results
N_PAGES_FALLBACK = 10             # pages produced with the routing service switched off
N_REFERENCE_CASES = 100           # estimate-emissions oracle cases
N_REFDATA_CALLS = 60              # product calls for the 1.2 s reference-data check (free routing plan: 40 requests a minute)
N_MC = 1000                       # Monte Carlo runs
MC_SEED = 20261202
SAMPLE_SEED = 14
KS_ALPHA = 0.05                   # model-credibility check (simulation versus operating product)
BOUNDARY_G = 0.03                 # "to the nearest gram" (requirement 3.4.6.1): see criterion 6.3

# --------------------------------------------------------------------------- the two selected needs
SELECTED_NEEDS = [
    ("1.1.2", "See what my trip emitted", "2.1.2"),
    ("1.1.3", "Know where the numbers come from", "2.1.3"),
]
TYPES = {"SR": "Stakeholder requirement", "SF": "System functional requirement", "SN": "System non-functional requirement",
         "SS": "System specification"}

# --------------------------------------------------------------------------- the eight verification requirements
# number (model 11.7), name, verifies (requirement number), type, need, method (Innoslate label), statement, success criterion, why this method
VRS = [
    dict(number="6.1", name="verify the trip result shows grams of CO2e and the difference from driving", verifies="2.1.2", rtype="SR", need="1.1.2",
         method="Demonstration", activities=["TC.3", "TC.4"],
         statement="The verification activity shall show that the operating product displays, for each compared way and for each confirmed trip, the estimated CO2e in grams and its difference from the always-drive baseline.",
         criterion="Conditions: product started as a grader starts it (python -m src.main_web, local explanation model on, routing key present, TCAT index built); one signed-in test account with consent; leaving time 2026-12-02 09:00. "
                   "Trials: 3 place pairs (Upson Hall to Ithaca Commons; Cornell Gates Hall to Collegetown; Olin Library to Willard Straight Hall), each planned once with a bike listed and one way confirmed. "
                   "Pass: in 3 of 3 plans every comparison card carries a CO2e figure in grams and a difference statement ('less than driving' or 'the driving baseline'); in 3 of 3 confirmed trips the done page states the CO2e of the trip in grams and the grams saved; the 50 pages of TC.4 carry the same on every card (50 of 50). Any card without both = fail. No statistic: a demonstration shows that the capability exists; its time is V 6.5.",
         why="The requirement states a capability a person can see on the screen. A demonstration needs no instrumentation and no sample; the credible evidence is the screen itself. A test would add nothing here because the quantity measured, the 3 s, is the subject of 6.5."),
    dict(number="6.2", name="verify each result discloses the factor source, version and distance convention", verifies="2.1.3", rtype="SR", need="1.1.3",
         method="Inspection", activities=["TC.4"],
         statement="The verification activity shall show that every sampled displayed trip result states the emission factor source, the factor version and the distance convention.",
         criterion="Conditions: operating product as in 6.1. Trials: 50 plan pages for 50 place pairs drawn at random (seed 14) from the 8 sample places; an inspection checklist applied by script to the page text. "
                   "Pass: 50 of 50 pages state (a) the factor source (the words 'EPA GHG Emission Factors Hub'), (b) the factor version identifier of the factor set in use (epa-hub-2025-01), (c) the distance convention (the words 'one-way'). 50 of 50 gives a one-sided 95% lower bound of 0.942 on the share of conforming pages. Any page missing any of the three = fail. (SPEC.md acceptance criterion of 2.1.3: sample of 50, all three, 100 percent.)",
         why="Presence of three items in displayed text is a property of the text. A checklist over 50 pages costs seconds and is exactly the acceptance method SPEC.md names. Asking users whether they could find the source would cost sessions and test comprehension, not disclosure."),
    dict(number="6.3", name="verify emissions are estimated correctly from the published factors", verifies="3.3.1.3", rtype="SF", need="1.1.2",
         method="Test", activities=["TC.1", "TC.2"],
         statement="The verification activity shall show that the estimate of CO2e for a trip equals distance times the published factor, to the nearest gram.",
         criterion="Conditions: the comparison code of C.2 (src/c2_application_service/comparison.py, bus_comparison and the estimate path) with route lookups replaced by given distances, so that only the arithmetic and the factor lookup are under test. "
                   "Trials: 100 cases, 25 distances drawn at random (seed 14) from 0.1 km to 50 km for each of drive, bus, walk and bike. Oracle: an independent recomputation written in the test from the published EPA Hub table values (0.297 kg CO2, 0.0059 g CH4, 0.0053 g N2O per vehicle-mile; 0.066 kg, 0.0046 g, 0.0019 g per passenger-mile; IPCC AR5 GWP 28 and 265; 1.609344 km per mile; walk and bike 0). "
                   "Pass: the product value equals the oracle value rounded to the nearest whole gram in 100 of 100 cases (a 1 g difference is accepted only where the exact oracle value lies within 0.03 g of a rounding boundary, because the factor set is held to 0.001 g/km, requirement 5.5.7, which moves a value by at most 0.025 g at 50 km), plus the three hand cases 10 km drive = 1855 g, 10 km bus = 414 g, 10 km walk = 0 g.",
         why="A numeric result with a known right answer is checked most cheaply and most strongly by an automated oracle test; it is repeatable on every change. Inspection of the code would not exercise rounding, and an analysis of the formula would not exercise the code."),
    dict(number="6.4", name="verify the commute results are presented as specified", verifies="3.3.1.6", rtype="SF", need="1.1.3",
         method="Test", activities=["TC.2", "TC.3"],
         statement="The verification activity shall show that the full automated test suite, written against the acceptance criteria of the requirements, passes.",
         criterion="Conditions: a machine with the pinned requirements.txt installed and the TCAT index built (python -m src.update_transit); command python -m unittest discover -s tests -t . Trials: every test in tests/ (one run). "
                   "Pass: 0 failures, 0 errors, 0 skipped. Any failure must be explained in the report, not deleted. In addition the tests that name requirements 2.1.2, 2.1.3 and 2.1.10 (test_uc1_walking_skeleton, test_web_app, test_c4_guardrail, test_integration_ch13, test_functional_requirements) must all be among those that ran and passed.",
         why="The suite exists, runs in about 35 s and covers 500+ checks at no extra cost. A demonstration would cover three cases of what the suite covers 500 of."),
    dict(number="6.5", name="verify each trip result is displayed within 3 seconds", verifies="3.4.2.1", rtype="SN", need="1.1.2",
         method="Analysis", activities=["TC.5", "TC.6", "TC.7", "TC.9"],
         statement="The verification activity shall show, by statistical analysis of measured and simulated response times, that the plan page is displayed within 3 seconds of submission.",
         criterion="Time measured: from sending the plan request to receiving the whole HTML page, by an HTTP client on the same machine (browser drawing time is not included; this is stated as a limit of the evidence). Conditions: operating product as in 6.1, route and place caches empty at the start of the campaign, plans drawn at random with replacement (seed 14) from the 56 ordered pairs of the 8 sample places. "
                   "Statistic: one-sided 95% exact lower bound on P(time <= 3.0 s). Pass requires all three: (a) one user at a time, 100 trials: lower bound >= 0.90; (b) 8 users at once, 5 rounds = 40 trials: lower bound >= 0.90; (c) 16 users at once, 5 rounds = 80 trials: lower bound >= 0.90. "
                   "Supporting evidence, not part of the pass rule: Monte Carlo of the concurrent-dispatch scenario SC.2 (1000 runs, seed 20261202) with P(response_plan <= 3 s) lower bound >= 0.95. The requirement text sets no load, so the hardest condition (c) is part of it.",
         why="The requirement bounds a random time, so one timing proves nothing and a mean hides the slow trials. A set of timed trials with an exact binomial bound is the cheapest design that supports a probability statement with stated confidence; the load levels use the same harness and cost minutes."),
    dict(number="6.6", name="verify route-based figures are labelled as estimates with their source", verifies="3.4.6.2", rtype="SN", need="1.1.3",
         method="Inspection", activities=["TC.4"],
         statement="The verification activity shall show that every plan page carrying route-based figures says they are estimates and names the route-data source, including when the routing service is unavailable.",
         criterion="Conditions: as in 6.2, plus 10 plan pages produced with the routing service switched off (ECOCOMMUTE_NO_ORS=1) so the product uses its labelled straight-line fallback. Trials: the 50 live pages of 6.2 and the 10 fallback pages (60). "
                   "Pass: 60 of 60 pages contain (a) the word 'estimate', (b) a 'Route data:' statement naming the source; and each of the 10 fallback pages names the straight-line estimate as the source. Any page without all = fail.",
         why="Labels are text on a page; a checklist over the pages the campaign already produced adds only the 10 forced-fallback pages and covers the case where a label matters most, when the figure is only an estimate."),
    dict(number="6.7", name="verify reference data are returned within 1.2 seconds", verifies="5.5.3", rtype="SS", need="1.1.2",
         method="Modeling & Simulation", activities=["TC.8", "TC.9", "TC.10"],
         statement="The verification activity shall show, by simulation validated against measurements of the operating product, that the Reference Data Subsystem returns the trip forecast and factor record within 1.2 seconds.",
         criterion="(i) Simulation: Chapter 10 Monte Carlo model, as-built scenario SC.2 (concurrent dispatch, ADR 0012), 1000 runs, seed 20261202: lower bound on P(refdata <= 1.2 s) >= 0.95. "
                   "(ii) Operating product: C.3 weather call and C.0.2 forecast resolution timed 60 times (one call at a time, 1 s apart); a call counts as returned only if a real forecast arrives within 1.2 s (the fallback after the deadline counts as a miss); lower bound on P(returned <= 1.2 s) >= 0.90. "
                   "(iii) Credibility of (i): two-sample Kolmogorov-Smirnov test of the 60 measured call times against 1000 simulated weather-call times (action 'wx' of SC.2) at alpha = 0.05. If the test rejects, the simulation is reported as not credible for the as-built system and (i) does not count; the requirement is then passed on (ii) alone. "
                   "Pass: (ii) met, and (i) met or declared not credible under (iii).",
         why="A latency distribution of an external service is expensive to sample live over several hours and the free routing plan allows 40 requests a minute. The Chapter 10 model exists and costs seconds to run; but its durations were assumed, so a modest sample of the real call is taken to test it. The model supports the requirement only if the measurements do not contradict it."),
    dict(number="6.8", name="verify the factor selection returns the published factor and its provenance for every mode", verifies="5.4.2", rtype="SS", need="1.1.3",
         method="Test", activities=["TC.1", "TC.2"],
         statement="The verification activity shall show that select_emission_factor returns, for each mode of the product, the factor of the shipped factor set with its source, units, geography and version, or a labelled placeholder where no published factor exists.",
         criterion="Conditions: src/c0_2_reference_data/select_emission_factor.py called with the shipped factor set (no explicit set). Trials: every mode the product offers (drive, bus, walk, bike, scooter, carpool) = 6 of 6 (exhaustive). "
                   "Pass: for drive, bus, walk and bike the returned g/km equals the oracle of 6.3 within 0.001 g/km and source, units, geography and version are non-empty and name the EPA Hub factor set; for scooter and carpool the record is marked as a placeholder (source says placeholder); 6 of 6 modes.",
         why="The set of modes is finite, so an exhaustive test is cheaper and stronger than a sample; no statistic is needed."),
]

# --------------------------------------------------------------------------- verification activities (the Test Cases of the Test Suite)
# id, name, kind, setup, expected result (what the criteria above require), verifies (verification requirements)
ACTIVITIES = [
    dict(id="TC.1", name="Reference-case oracle test of the emission estimate and factor selection", kind="Test",
         setup="No server. Oracle computed from the EPA table values typed in the harness, independent of src/c0_2_reference_data. 100 random distances x 4 modes, 3 hand cases, 6 modes of select_emission_factor.",
         expected="100 of 100 estimates within 0.5 g; hand cases exact; 6 of 6 modes return the expected factor or a labelled placeholder.", verifies=["6.3", "6.8"]),
    dict(id="TC.2", name="Full automated test suite on the pinned requirements", kind="Test",
         setup="Pinned requirements.txt, TCAT index built, python -m unittest discover -s tests -t .",
         expected="0 failures, 0 errors, 0 skipped; the tests named for 2.1.2, 2.1.3 and 2.1.10 ran and passed.", verifies=["6.3", "6.4", "6.8"]),
    dict(id="TC.3", name="Demonstration of plan, confirm and read the result on the operating product", kind="Demonstration",
         setup="Server started with python -m src.main_web; signed-in test account with consent; 3 place pairs; bike listed; one way confirmed per plan.",
         expected="3 of 3 plans show grams and a difference on every card; 3 of 3 done pages state grams of CO2e and grams saved.", verifies=["6.1", "6.4"]),
    dict(id="TC.4", name="Inspection of 50 live plan pages and 10 forced-fallback pages", kind="Inspection",
         setup="50 random pairs (seed 14) with routing on; 10 pairs with ECOCOMMUTE_NO_ORS=1; checklist: source, version, distance convention, 'estimate', 'Route data:', grams and difference on every card.",
         expected="50 of 50 pages carry source, version and convention; 60 of 60 carry 'estimate' and 'Route data:'; every card carries grams and a difference.", verifies=["6.1", "6.2", "6.6"]),
    dict(id="TC.5", name="Response time, one user at a time (100 plans)", kind="Test",
         setup="Server as in TC.3, caches empty; 100 plans drawn at random with replacement from the 56 sample pairs, one after the other.",
         expected="Lower 95% bound on P(time <= 3 s) >= 0.90.", verifies=["6.5"]),
    dict(id="TC.6", name="Response time, 8 users at once (5 rounds, 40 plans)", kind="Test",
         setup="Eight signed-in browsers, one plan each at the same instant, five rounds, 8 s apart.",
         expected="Lower 95% bound on P(time <= 3 s) >= 0.90.", verifies=["6.5"]),
    dict(id="TC.7", name="Response time, 16 users at once (5 rounds, 80 plans)", kind="Test",
         setup="Sixteen signed-in browsers, one plan each at the same instant, five rounds, 8 s apart.",
         expected="Lower 95% bound on P(time <= 3 s) >= 0.90.", verifies=["6.5"]),
    dict(id="TC.8", name="Reference-data return time on the operating product (60 calls)", kind="Test",
         setup="C.3 current_weather and C.0.2 resolve_trip_forecast called in process, 60 times, 1 s apart, real Open-Meteo.",
         expected="Lower 95% bound on P(real forecast returned <= 1.2 s) >= 0.90.", verifies=["6.7"]),
    dict(id="TC.9", name="Monte Carlo of the as-built plan scenario SC.2 (1000 runs)", kind="Modeling & Simulation",
         setup="Chapter 10 engine (docs/ch10/sim), scenario 2, seed 20261202, 1000 runs.",
         expected="Lower 95% bound on P(response_plan <= 3 s) >= 0.95 and on P(refdata <= 1.2 s) >= 0.95.", verifies=["6.5", "6.7"]),
    dict(id="TC.10", name="Credibility check: simulated against measured weather-call times", kind="Analysis",
         setup="Two-sample Kolmogorov-Smirnov test, alpha 0.05, 1000 simulated 'wx' durations against the 60 measured call times of TC.8.",
         expected="Test does not reject (model credible) or the simulation is declared not credible.", verifies=["6.7"]),
    dict(id="TC.11", name="Containment of wrong explanations and readability of live explanations (validation of need 1.1.8)", kind="Test",
         setup="13 scripted well-formed-but-wrong replies through the guardrail; 50 live explanations from the operating product with the local model on.",
         expected="13 of 13 wrong replies contained; every shown explanation passes the guardrail by construction; readability measured, not pass/fail.", verifies=[]),
]
ACTIVITY_VERIFIES_REQ = {"TC.11": ["2.1.10"]}   # a test case traced to a requirement outside the eight (validation evidence)
