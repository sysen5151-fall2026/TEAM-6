"""Text and tables of the Chapter 14 report that are not computed from the model: team, validation, handover, support and disposal concepts.

Numbers that were measured are read from the results (the functions take R, the results of docs/ch14/data/verification_results.json);
statements about the product are taken from the repository files named next to them. The report builder prints these; edit here, rebuild.
"""
import json
import os

import data14 as D
import criteria14 as C

DATA = D.DATA

TEAM = [
    ("Luyu Chen", "Project Manager and Integration Lead", "Verification harness and the runs on the operating product; non-conformance dispositions and the corrective change to the product; clean-machine check and the handover package; integration of the report and model 11.7 import."),
    ("Mingjie Fang", "Quality, Risk and Documentation Lead", "Review of the success criteria before the runs; model quality checks and Intelligence findings; support, maintenance and disposal concepts; assessment-criteria check; link to the risk register."),
    ("Karen Li", "Product and Stakeholder Lead", "Choice of the two needs; validation against the needs (evidence, proxy, residual gap) and the propagation failures; operation steps of the handover as a Commuter and an administrator would follow them."),
    ("Yinping Yin", "Sustainability Data and Analysis Lead", "Statistical design (exact bounds, Monte Carlo, credibility test); the emission-factor oracle of TC.1; data dependencies and refresh assumptions of the handover."),
    ("Yiyang Zou", "Technical Architecture Lead", "Model 11.7: verification requirements, Test Suite and VCRM in Innoslate; as-built reconciliation and decision records; ADR 0016."),
]

WHY_NEEDS = ("The two needs are **1.1.2 See what my trip emitted** and **1.1.3 Know where the numbers come from**. They are the two the product is for (a Commuter sees a figure and can see where it came from), their chains are complete in the model (a stakeholder requirement, "
             "system functional, system non-functional and system specification requirements all trace from them, which most needs lack: see Section 7.3), and between them they need a measured limit, a computed figure and a disclosure to be verified, so each of the methods of the course is useful on at least one of them. "
             "Table %d reads the trace from the `traced to` relationships of the model.")


# --------------------------------------------------------------------------------------------- reading of results
def response_reading(R):
    A = R["activities"]
    s5, s6, s7 = (A[k]["stats"] for k in ("TC.5", "TC.6", "TC.7"))
    t5, t6, t7 = (A[k]["trials"] for k in ("TC.5", "TC.6", "TC.7"))
    est = lambda t: sum(r["estimate_page"] for r in t)
    out = ("**Reading.** One user at a time (a), %d of %d pages were inside 3 s (median %.2f s, slowest %.2f s); eight users at once (b), %d of %d (median %.2f s, slowest %.2f s); sixteen users at once (c), only %d of %d (median %.2f s, 95th percentile %.2f s, slowest %.2f s). "
           "The pre-registered rule needs all three lower bounds to reach 0.90, so **6.5 is not met, because of (c)**; (a) and (b) are met. "
           % (s5["within_3s"], s5["n"], s5["median_s"], s5["max_s"], s6["within_3s"], s6["n"], s6["median_s"], s6["max_s"], s7["within_3s"], s7["n"], s7["median_s"], s7["p95_s"], s7["max_s"]))
    out += ("**What the pages were.** In %d of the %d sequential pages the product showed the labelled straight-line estimate instead of routed distances (the routing service had refused, answered late or was paused after a refusal; the free plan allows 40 requests a minute and a sequential campaign of three requests a plan exceeds it). The estimate is quick: the median of those pages is %.2f s. "
            "Under 8 users %d of %d and under 16 users %d of %d pages were estimates. So (a) says that the page is inside 3 s when the routes are mostly the labelled fallback; the supplementary TC.5b below times the plan when real routes are used. "
            % (est(t5), len(t5), sorted(r["seconds"] for r in t5 if r["estimate_page"])[est(t5) // 2] if est(t5) else 0, est(t6), len(t6), est(t7), len(t7)))
    if "TC.5b" in A:
        b = A["TC.5b"]["stats"]
        out += ("**Supplementary TC.5b** (added after this was seen, not part of the pass rule): one plan every 5.5 s, each of the 56 place pairs once, so the quota is respected. %d of %d pages used real routes; %d of those %d were inside 3 s (lower bound %.3f), median %.2f s, 95th percentile %.2f s, slowest %.2f s. "
                % (b["n_live"], b["n_all"], b["within_3s_live"], b["n_live"], b["lower_bound_live"], b["median_live_s"] or 0, b["p95_live_s"] or 0, b["max_live_s"] or 0))
    if "TC.7b" in A:
        b = A["TC.7b"]["stats"]
        out += ("**Diagnostic TC.7b** (the 16-user campaign again with the language model off, added after TC.7 failed): %d of %d inside 3 s, lower bound %.3f, median %.2f s, slowest %.2f s. %s"
                % (b["within_3s"], b["n"], b["lower_bound"], b["median_s"], b["max_s"],
                   "With the model off the 16-user condition is met, so the optional model's single request slot is the cause of the failure of (c) and the template mode removes it." if b["met"] else
                   "With the model off the 16-user condition is still not met, so the model is not the only cause: the server's eight threads and the Python interpreter are shared by 16 simultaneous page builds."))
    return out


def simulation_reading(R):
    A = R["activities"]
    ks, p5 = A["TC.10"]["stats"], A["TC.5"]["stats"]
    if ks["credible"]:
        return "The simulation therefore counts as evidence, and it supports the requirement."
    return ("The simulation assumed a weather call of 0.4 s on average (a normal distribution with sd 0.1 s, fixed in Chapter 10 before anything was measured); the measured call took a median of %.3f s from this machine. "
            "By the rule written before the run, a simulation that the measurements contradict does not count towards 6.7, so **6.7 is passed on the operating-product sample alone**. The simulation is not discarded: it is pessimistic by an order of magnitude for this call and still predicts every run inside 1.2 s and 3 s, "
            "which makes it an upper bound, not a prediction. Its median plan-page time (%.2f s) is also about three times the one-user measurement (%.2f s). The model needs recalibrating from the measured spans of Chapter 10 before it is used to predict anything else."
            % (ks["measured_median_s"], A["TC.9"]["stats"]["summaries"]["response_plan"]["p50"], p5["median_s"]))


def tc8_note(R):
    A = R["activities"]
    first = A.get("TC.8_first_run_one_place")
    if not first:
        return ""
    return ("The first version of this activity called one place 60 times; the provider could answer an identical query from its own cache, so it was re-run with 60 distinct coordinates. The first run is kept in the results file (%s); the verdict was the same."
            % first["summary"])


def disposition(nc_id, R, R1, short=False):
    A = R["activities"]
    if nc_id == "NC-1":
        f2 = A["TC.4"]["vr_6_2"]
        tests = _disclosure_tests()
        lines = [
            "**Cause.** Requirement 2.1.3 (the factor source, the factor version and the distance convention with each result) was built for the command-line result of the walking skeleton (src/c1_web_front_end/front_end.py prints all three). The plan-first web page built later (divergence DR-01) shows a general sentence naming the EPA source but not the version identifier or the distance convention, and no test checked the web page for them. Chapter 13 had marked 2.1.3 as built with the acceptance measure open (\"inspection of 50 displayed results not yet done\"): the inspection of this chapter is that measure, and it found what the dagger warned of.",
            "**Decision (DEC.2).** The requirement stays as written; the product was changed. The plan page now carries the factor set version identifier and the sentence \"Distances: each way uses its own one-way route distance for this trip.\" next to the factor source; the page template and src/c1_web_front_end/web_app.py were changed and %s were added (tests/test_disclosure_ch14.py)." % tests,
            "**Re-verification.** TC.4 was run again on the changed product: %d of %d pages carry all three items (lower bound %.3f). The automated suite was re-run (%d tests, %d failures)." % (f2["pass_n"], f2["n"], f2["lower_bound"], A["TC.2"]["ran"], A["TC.2"]["failures"]),
            "**What this shows.** The first run is kept in the Actual Result of Test Case TC.4 and in docs/ch14/data/verification_results_run1_before_correction.json, so the record shows a verification that found a real non-conformance, not one written to pass.",
        ]
        return lines[:1] if short else lines
    s = A["TC.7"]["stats"]
    b = A.get("TC.7b", {}).get("stats")
    lines = [
        "**Evidence.** %d of %d plans were inside 3 s with 16 users planning at the same moment (lower bound %.3f against 0.90); the slowest took %.2f s. Chapter 13 had recorded the same behaviour as open defect D-8, and the criterion was written with that knowledge: requirement 3.4.2.1 sets no load, so the hard condition is part of it." % (s["within_3s"], s["n"], s["lower_bound"], s["max_s"]),
        "**Cause.** %s" % ("The 16-user campaign with the language model off meets the limit (TC.7b: %d of %d), so the optional model is the cause: it answers one request at a time, a plan that has to wait for it is held for up to its 2 s budget, and a plan whose model reply is then rejected or late falls back to the template only afterwards. Of the %d plans slower than 3 s, %d showed model wording and %d the template sentence, so waiting for the model slows both kinds of page." % (b["within_3s"], b["n"], sum(r["seconds"] > 3 for r in A["TC.7"]["trials"]), sum(r["seconds"] > 3 and r["explainer"] == "model" for r in A["TC.7"]["trials"]), sum(r["seconds"] > 3 and r["explainer"] != "model" for r in A["TC.7"]["trials"])) if b and b["met"] else
                           "The 16-user campaign with the model off (TC.7b: %s) is %s, so the model is not the only cause." % ("%d of %d" % (b["within_3s"], b["n"]) if b else "not run", "also short of the limit" if b else "")),
        "**Decision (DEC.3).** Requirement 3.4.2.1 is not reworded and the team claims no waiver. The non-conformance stays **open**. Its consequence is recorded as a known limit in the handover (Section 8.5): the product meets 3 s for one user (a) and for 8 simultaneous users (b); with 16 it does not, by up to %.1f s. The sponsor decides whether 16 simultaneous planners are in the pilot's scope; for that decision a requirement is missing (Section 7.3, P-6)." % max(0.0, s["max_s"] - C.RESPONSE_LIMIT_S),
        "**Mitigation available now.** Run the pilot with the model off for any session expected to exceed 8 simultaneous planners (unset ECOCOMMUTE_EXPLAINER): the page then shows the template sentence, which is the authoritative text." if b and b["met"] else
        "**Mitigation available now.** Keep the pilot below 8 simultaneous planners; the load-shedding design (queueing the model call, or a larger thread pool) is a change to C.2/C.4 that would be a new Chapter 13-style integration step.",
    ]
    return lines[:1] if short else lines


def nc_table(R, R1):
    """The register: short statements; the full account of each is in Section 5.5."""
    A = R["activities"]
    rows = []
    for nc in D.nonconformances(R):
        if nc["id"] == "NC-1":
            f1, f2 = R1["activities"]["TC.4"]["vr_6_2"], A["TC.4"]["vr_6_2"]
            rows.append([nc["id"], "2.1.3 (VR 6.2)", "First run of TC.4: %d of %d pages carried source, version and convention" % (f1["pass_n"], f1["n"]),
                         "The plan-first web page was built without version and convention; no test looked at the page",
                         "Product corrected (template, web_app), %s added; TC.4 re-run: %d of %d. Requirement unchanged" % (_disclosure_tests(), f2["pass_n"], f2["n"]), "Closed"])
        else:
            s, b = A["TC.7"]["stats"], A.get("TC.7b", {}).get("stats")
            rows.append([nc["id"], "%s (VR %s)" % (nc["req"], nc["vr"]), "16 users at once: %d of %d within 3 s (lower bound %.2f against 0.90)" % (s["within_3s"], s["n"], s["lower_bound"]),
                         ("The optional language model answers one request at a time; with it off %d of %d are within 3 s (TC.7b)" % (b["within_3s"], b["n"])) if b else "Not diagnosed",
                         "Open. Requirement unchanged, no waiver; limit in the handover; the sponsor sets a concurrency requirement (P-6)", "Open"])
    return rows


def _disclosure_tests():
    p = os.path.join(D.ROOT, "tests", "test_disclosure_ch14.py")
    if not os.path.exists(p):
        return "tests"
    n = open(p, encoding="utf-8").read().count("    def test_")
    return "%d tests" % n


def intelligence_text():
    return ("The team imported model 11.7 into Innoslate and ran Intelligence on the whole project: it reports no errors. "
            "The file-level check above covers the checks the assignment names (duplicates, orphans, broken traces, unnamed elements) independently of Innoslate.")


SUITE_GAPS = [
    "Of the 140 leaf requirements of the model, the Test Suite traces Test Cases to the chains of two needs only. The other requirements are tied to tests in the Chapter 13 traceability table, not by `verifies` relationships in the model; making them Test Cases is mechanical (the table names the module and test of each) and was not done.",
    "No Test Case covers the acceptance measures that need people: the 30 s entry task (2.1.1), comprehension of the estimate (2.1.2), the 80 percent feasibility rating (2.1.4), the 90 percent suggestion rate (2.1.18) and the accessibility conformance audit (2.1.9, 2.5.3). They remain open and are listed in Section 7.",
    "The load Test Cases measure one machine and one network; the page time is measured at an HTTP client, not at browser paint, on one device, not the three reference devices of the acceptance criterion of 2.1.2.",
]

# --------------------------------------------------------------------------------------------- validation
VALIDATION_INTRO = ("Verification asked whether each requirement is met. Validation asks whether the product does what the **stakeholder needs** said, and that can fail even when every requirement is verified, because a requirement may restate a need only in part. "
                    "So this section starts from the needs of the Stakeholder Needs Document, not from the requirements. For each need the table gives the evidence that exists, who validates it (the stakeholder, or a proxy where the stakeholder is outside the team), whether the evidence supports the need, and the gap that remains. "
                    "Section 7.3 then looks for needs that were lost between need and requirement.")

PROXY_NOTE = ("**Who the proxies are.** The stakeholders are the Commuter (SH.1), the Pilot Administrator and Pilot Sponsor (SH.2), the Company Sponsor (SH.3), the Method Reviewer (SH.4) and the Assurance Reviewer (SH.5). None of them has used the product except as noted for the two proxy demonstrations. "
              "The proxy is the member of the team who holds the matching role in the project (Karen Li, Product and Stakeholder Lead, for the Commuter; Luyu Chen, Project Manager, for the sponsors and the administrator; Yinping Yin, who reviewed the factors, for the Method Reviewer; Mingjie Fang, Quality and Risk Lead, for the Assurance Reviewer). "
              "A proxy is a team member reading the evidence as that stakeholder would, which is weaker than the stakeholder doing it and is not a substitute for the pilot. Apart from the demonstration of Section 7.2, no proxy sign-off has been collected; the Status column is the assessment of the evidence, not a sign-off.")

CMR = "Karen Li (Commuter proxy)"
SPN = "Luyu Chen (sponsor and administrator proxy)"
MTH = "Yinping Yin (Method Reviewer; reviewed the factors 2026-11-09)"
ASR = "Mingjie Fang (Assurance Reviewer proxy)"

VALIDATION = list(range(29))  # the table has 29 rows; validation_rows() builds them


def validation_rows(R):
    A = R["activities"]
    t5, t6, t7 = A["TC.5"]["stats"], A["TC.6"]["stats"], A["TC.7"]["stats"]
    t4 = A["TC.4"]
    rd = A["TC.11"]["readability_summary"]
    cont = A["TC.11"]["containment"]
    src = A["TC.11"]["explanation_sources"]
    nplans = sum(src.values())
    model_n = src.get("model", 0)
    S, P, N = "Supported", "Partly supported", "Not validated"
    return [
        ("1.1.1", "Log my commute quickly", "TC.3: a plan and a confirmation take two requests and no typing of a distance; machine time to the page median %.2f s (TC.5). Human time not measured." % t5["median_s"], CMR, P,
         "The 30 s timed session (at least 20 people, five trips each, 80 percent) was never run. The built flow is plan, choose, confirm, not typed entry (DR-01), so the measure of 2.1.1 no longer matches the product (P-2, Section 7.3)."),
        ("1.1.2", "See what my trip emitted", "6.1 met: %d of %d cards of the 50 inspected pages and 3 of 3 done pages show grams of CO2e and the difference from driving; 6.3 met: figures equal the published factors to the nearest gram; 6.5 met for 1 and 8 users. Proxy demonstration 2026-12-03: Riley (a classmate) planned Upson Hall to Ithaca Commons, saw the result in about 1 s, read back the walking figure (0 CO2e, 365 g less than driving) and said in their own words that it is the saving from walking one way instead of driving; judged: met." % (t4["vr_6_1"]["cards_ok"], t4["vr_6_1"]["cards"]), "Riley (classmate, outside the team); Karen Li (Commuter proxy) for the rest", S,
         "One person, not the 80-percent survey of 2.1.2. The 3 s is measured at an HTTP client on one machine and is not met for 16 simultaneous users (NC-2, P-6)."),
        ("1.1.3", "Know where the numbers come from", "6.2 and 6.6 met after the correction of NC-1: %d of %d pages state source, version and distance convention (first run 0 of 50). 6.8: provenance returned for every mode. Proxy demonstration 2026-12-03: Liudi (a classmate), asked without prompting where the number comes from, found the note under the cards in 12 s and named the factor version epa-hub-2025-01 and the one-way route distance; judged: met." % (t4["vr_6_2"]["pass_n"], t4["vr_6_2"]["n"]), "Liudi (classmate, outside the team); Yinping Yin (Method Reviewer) for the factors", S,
         "One person, unprompted findability not tested at scale (P-7); the scooter and carpool factors are placeholders."),
        ("1.1.4", "Get advice I can use", "Rule tests (tests/test_recommend, 21) and live pages: every plan page carried a recommendation and a reason; weather rules applied or said not applied.", CMR, P,
         "The 80 percent rating of feasibility by Commuters was not collected. Weather is the current condition at the start place, not the forecast for the trip hour (DR-05)."),
        ("1.1.5", "Track my progress", "Trend and achievements tests; the done page and Achievements page list the confirmed trip (TC.3).", CMR, P,
         "Weekly and monthly totals sum all trips and are not windowed (DR-11): the built behaviour differs from the need."),
        ("1.1.6", "Keep my trips private", "Per-account store; tests of access, log-in lock-out and password hashing (test_auth_web, test_accounts); the shared tree shows only a total.", ASR, P,
         "No penetration test; the place labels of confirmed trips are kept (TR.10); the product runs over plain http unless a tunnel is used (TR.15)."),
        ("1.1.7", "Use it without barriers", "Automated accessibility subset on seven pages (language, title, landmarks, headings, labels, alternative text, tab order).", CMR, N,
         "No conformance audit and no keyboard or screen-reader walk-through. The need is wider than WCAG 2.2 AA (a phone, a slow network, a first-time user); the requirement covers only the standard (P-5)."),
        ("1.1.8", "Understand my result in plain words", "TC.11: %d distinct model-worded explanations read: median Flesch reading ease %.1f (plain English, about grade %.1f), none above grade %.1f; containment of wrong text: %d of %d scripted wrong replies kept off the page; the model's text was shown in %d of %d live plans, the template's in the rest." % (rd["n"], rd["median_flesch"], rd["median_grade"], rd["max_grade"], sum(not r["model_text_reached_page"] for r in cont), len(cont), model_n, nplans), CMR, P,
         "Readability is a proxy for plain words, and the sentences still carry units such as \"g CO2e\" or \"grams of CO2 emissions\". No comprehension test. This need lost its non-functional requirement entirely (P-1)."),
        ("1.1.9", "Compare every way before I choose", "TC.3 and TC.4: every compared way carries time, distance, CO2e and the difference from driving; bus row from the TCAT timetable when a direct ride exists.", CMR, P,
         "The 80 percent target of Commuters naming the lowest-emission feasible way from the screen was not measured."),
        ("1.1.10", "Enjoy steady green choices", "Badge rules are tested (test_achievements, 30).", CMR, N,
         "Whether badges keep anyone choosing green cannot be known before the pilot; the requirements count badges, not behaviour (P-4)."),
        ("1.1.11", "See what we achieve together", "Garden page and campus tree total, tested; demo data labelled as such.", CMR, P,
         "22 kg of CO2e per tree is an assumption without a cited source (TR.12); no campus participation exists yet."),
        ("1.1.12", "Plan with the real bus schedule", "TCAT schedule index in use (feed to 2026-12-19); tests of 81 transit cases; the bus row appears when a direct ride exists, else the page says why.", CMR, P,
         "It is the published timetable, not live positions; no transfers; the feed expires on 2026-12-19 and its terms were checked by Luyu Chen only."),
        ("1.1.13", "Compare only what I have, and share rides fairly", "Owned vehicles listed on the plan page; carpool share tested (test_carpool, 13).", CMR, P, "The carpool and scooter factors are labelled placeholders."),
        ("1.1.14", "Keep my trips between visits", "Per-account trips in SQLite; a confirmed trip is listed on Achievements (TC.3).", CMR, S, "None beyond backup: the file is on one computer (TR.14)."),
        ("1.2.1", "Report program participation", "src/c0_7_reporting produces the participation summary with small-group suppression (test_reporting).", SPN, N,
         "No administrator page or role: the administrator cannot obtain the summary without running code. The need was lost between 2.2.1 and the interface (P-3)."),
        ("1.2.2", "Protect individuals in reports", "Suppression of groups below 5 tested for sizes 1 to 10; export equals the approved summary.", ASR, P, "The threshold 5 awaits the sponsor; the campus tree total is not suppressed."),
        ("1.2.3", "Keep the service running", "service_check measures availability; the server stayed up through every campaign of this chapter.", SPN, N,
         "No pilot month measured; the service is a laptop (DR-10, TR.7). The tool exists, the 99.5 percent was never measured."),
        ("1.2.4", "Encourage campus-wide participation", "Garden page and shared goal exist.", SPN, N, "No participation data; the requirement counts a shared total, not participation (P-4)."),
        ("1.3.1", "Stay within the approved investment", "Cost model of Chapters 8 to 11 and test_cost_analysis.", SPN, P, "No cost actuals recorded."),
        ("1.3.2", "Get pilot evidence for the launch decision", "pilot_measures lists each measure and states what is not measured.", SPN, N, "The pilot has not run."),
        ("1.3.3", "Keep the scope under control", "Coarse location handling tested (test_persistent_cache; the own position is never cached).", SPN, P, "Not inspected over the whole client."),
        ("1.3.4", "Retire the service cleanly", "Export of approved aggregates and per-account deletion exist and are tested; Section 9.3 is the disposal concept.", SPN, P, "The retirement was never rehearsed."),
        ("1.3.5", "Keep the pilot to invited participants", "Invite-only accounts (test_accounts, test_manage).", SPN, P, "Three shared codes admit many accounts (TR.15)."),
        ("1.4.1", "Trace every number to a source", "6.2, 6.3, 6.6, 6.8 met: factor source and version on the page, figures equal to the published table, route-data source named.", MTH, S, "Placeholder factors for scooter and carpool are labelled as such."),
        ("1.4.2", "Compare against a fair baseline", "Baseline is the drive route times the drive factor of the same trip; tested.", MTH, P, "No agreed set of reference cases beyond the oracle of TC.1."),
        ("1.4.3", "Avoid overclaiming savings", "6.6: every page says 'estimate'; the guardrail rejects the invented-saving and overclaim replies (13 of 13 contained).", MTH, S, "The guardrail checks figures, modes and comparisons, not every possible claim (Section 8.6)."),
        ("1.5.1", "Minimise personal data", "Coarse weather query; own position not cached; consent gate.", ASR, P, "Confirmed trips keep start and destination labels (TR.10)."),
        ("1.5.2", "Get consent before storing trips", "test_consent: refused without consent, stored with, an audit finds no trip without one.", ASR, S, "The consent wording awaits the sponsor."),
        ("1.5.3", "Verify accessibility before the pilot", "Automated subset only (as 1.1.7).", ASR, N, "The audit this need asks for has not been done."),
    ]


def depth(R):
    A = R["activities"]
    t4, t3 = A["TC.4"], A["TC.3"]["rows"]
    s5, s6, s7 = (A[k]["stats"] for k in ("TC.5", "TC.6", "TC.7"))
    sb = A.get("TC.5b", {}).get("stats")
    return [
        ("**Need 1.1.2, See what my trip emitted** (held by the Commuter; proxy: Karen Li, Product and Stakeholder Lead).",
         "**Evidence that the delivered product satisfies it.** In the demonstration TC.3 a Commuter-proxy flow of plan, read, confirm worked on three place pairs: every compared way showed grams of CO2e and its difference from driving (%d of %d cards over the 50 inspected pages), and the done page of each confirmed trip stated its grams and the grams saved. The figures equal the published EPA factors times the route distance to the nearest gram (100 of 100 oracle cases, 6.3). "
         "In the proxy demonstration of 2026-12-03 (docs/ch14/validation/proxy_session.md) a classmate, Riley, who had not used the product, planned a trip, found the result in about one second, read back the walking figure and the saving against driving correctly, and explained in their own words that it is the saving of walking one way instead of driving; their verdict on \"does this show you what your trip emitted\" was met. "
         "The result appears quickly: median %.2f s for one user, and %d of %d pages inside 3 s for 8 users at once (6.5). With real routes at the free plan's pace the plan page took a median of %s s (TC.5b)."
         % (t4["vr_6_1"]["cards_ok"], t4["vr_6_1"]["cards"], s5["median_s"], s6["within_3s"], s6["n"], ("%.2f" % sb["median_live_s"]) if sb else "n/a"),
         "**Residual gap.** (1) The proxy session is one person; the 80 percent comprehension measure of 2.1.2 needs a survey. (2) The speed is not held for 16 people planning at once (%d of %d, NC-2): requirement 3.4.2.1 never said how many at once, so the need for a quick result was only partly expressed (P-6). (3) Times are measured to the page at an HTTP client on one laptop, not to browser paint on a phone." % (s7["within_3s"], s7["n"])),
        ("**Need 1.1.3, Know where the numbers come from** (held by the Commuter and the Method Reviewer; proxy: Yinping Yin, who reviewed the factors on 2026-11-09).",
         "**Evidence that the delivered product satisfies it.** After the correction of NC-1, %d of %d inspected plan pages state the factor source (EPA GHG Emission Factors Hub), the factor set version (epa-hub-2025-01) and the distance convention (one-way route distance), and %d of %d pages (including 10 produced with the routing service off) say the figures are estimates and name the route-data source (6.2, 6.6). The factor selection returns the published factor with its source, units, geography and version for every mode, and a labelled placeholder for the two modes with no published factor (6.8). In the proxy demonstration a second classmate, Liudi, asked where the number comes from, found the note under the cards in 12 seconds without being pointed to it, and identified the factor version (epa-hub-2025-01) and the one-way route distance; their verdict on \"do you know where the numbers come from\" was met."
         % (t4["vr_6_2"]["pass_n"], t4["vr_6_2"]["n"], t4["vr_6_6"]["pass_n"], t4["vr_6_6"]["n"]),
         "**Residual gap.** (1) The first build did not meet the requirement for version and convention at all (NC-1), which the Chapter 13 audit had flagged as an unrun acceptance measure; it was fixed, but it shows the need was only checked when someone inspected the page. (2) The requirement tests that the three items are *present*; the need says the Commuter should *know* where the numbers come from. The disclosure is a closing note below the cards; one proxy found it, and finding it unprompted has not been tested on more people (P-7). (3) The scooter and carpool factors are labelled placeholders, so for those two ways the honest answer to \"where does this come from\" is \"it is a stand-in\"."),
    ]


PROPAGATION_INTRO = ("Validation finds a different kind of fault from verification: the need was reasonable, the requirement was verified, and the product still misses the need because the requirement stated only part of it. "
                     "Reading the validation table (Section 7.1) against the traces of the model and the verification gives %d places where a need failed to propagate. The right-hand column is what the requirement should have said; these are **proposals** for the next revision, and no requirement of the model was changed (Section 10).")

PROXY_SESSION_NOTE = ("**The proxy demonstration.** The lab manual accepts a demonstration in front of a stakeholder proxy as validation evidence. On 2026-12-03 two classmates who did not write the product and had not used it acted as Commuter proxies, one for each need, following the script in docs/ch14/validation/proxy_session.md "
                      "(the filled record is in the repository): both found the result and the note under the cards, read the figures correctly and judged the need met, and neither suggested a wording change. This is two people, not a survey, and it is a short demonstration, not a measurement; it supports the two needs but does not establish the 80 percent rates of the acceptance criteria.")

PROPAGATION = [
    ("1.1.8 Understand my result in plain words → 2.1.10", "2.1.10 turned \"understand in plain words\" into \"explain from calculated facts\": correctness of the sentence, not understanding of it. It reaches a function and a specification but **no system non-functional requirement**, so nothing bounds readability, response time of the explanation or what happens when the model is absent (that was built, DR-02, but never required). (P-1)",
     "\"The EcoCommute system shall present with each result an explanation whose reading ease is at least 60 (Flesch) and that at least 80 percent of surveyed Commuters can restate correctly, and shall present it within the display time of 3.4.2.1 whether or not a language model is available.\""),
    ("1.1.1 Log my commute quickly → 2.1.1", "2.1.1 measures a typed-entry task. After the plan-first flow (DR-01) the thing a Commuter does is plan and confirm; the requirement still describes the old flow. (P-2)",
     "\"The EcoCommute system shall enable a Commuter to plan a trip and confirm the way taken in 30 seconds or less for at least 80 percent of timed tasks.\""),
    ("1.2.1 Report program participation → 2.2.1", "2.2.1 and 3.1.2.3 say the system provides the summary \"to the Pilot Administrator\" but no requirement says through what; the reporting module was built without a page or role (DR-09). The need is a report the administrator can obtain, and it was lost at the interface. (P-3)",
     "\"The EcoCommute system shall let a signed-in Pilot Administrator obtain the approved participation summary through the web application without command-line access.\""),
    ("1.1.10 Enjoy steady green choices and 1.2.4 Encourage campus-wide participation → 2.1.13, 2.1.14, 2.2.5", "The needs are about motivation and participation continuing; the requirements count badges earned and a shared total. A badge is not a sustained choice, and nothing measures whether people come back. These needs reach no non-functional requirement and no specification. (P-4)",
     "\"At least 50 percent of enrolled Commuters shall confirm a trip in at least three of the first four weeks, measured from the trip store.\""),
    ("1.1.7 Use it without barriers and 1.5.3 → 2.1.9, 2.5.3", "The need is wider than WCAG 2.2 AA: a first-time user on a phone and a slow network meet barriers a conformant page can still have. The requirement covers the standard only. (P-5)",
     "\"The EcoCommute system shall let a first-time Commuter on a phone-sized screen complete a plan and a confirmation without help, and shall conform to WCAG 2.2 Level AA.\""),
    ("1.1.3 Know where the numbers come from → 2.1.3", "2.1.3 turned \"know where the numbers come from\" into \"display the source, version and convention\": presence on the page, not that the Commuter can find and understand it. The first build met neither (NC-1); the fixed page meets presence only. (P-7)",
     "\"The EcoCommute system shall let a Commuter reach the source, version and distance convention of any displayed figure in one action from the result, and at least 80 percent of test Commuters shall locate it unaided.\""),
    ("1.1.2 See what my trip emitted, 1.2.3 Keep the service running → 3.4.2.1, 3.4.3.2", "3.4.2.1 sets 3 s with no load and 3.4.3.2 asks for 500 enrolled accounts: no requirement says how many Commuters plan at the same moment. The result is NC-2: the product is verified at 1 and 8 users and fails at 16 and nobody can say whether 16 is in scope. (P-6)",
     "\"The EcoCommute system shall display each trip result within 3 seconds with up to N Commuters planning at the same moment\", N chosen by the sponsor from the enrollment (500) and the pilot's usage; until then the product's limit is stated as 8."),
]


def chain_summary():
    import figures14 as F
    ents, _ = F.chain(D.MODEL_116)
    import collections
    import modelquery as MQ
    e, rels = MQ.load(D.MODEL_116)
    tt = collections.defaultdict(set)
    for s, r, t in rels:
        if r == "traced to":
            tt[s].add(t)

    def typ(n):
        return "SF" if n.startswith("3.3") else "SN" if n.startswith("3.4") else "SS" if n[:2] in ("4.", "5.") else None

    full = 0
    total = 0
    missing = collections.Counter()
    for x in e.values():
        if x["class"] == "Statement" and x["number"].startswith("1.") and x["number"].count(".") == 2:
            total += 1
            got = set()
            for r in tt[x["id"]]:
                if e[r]["number"].startswith("2."):
                    for t in tt[r]:
                        if typ(e[t]["number"]):
                            got.add(typ(e[t]["number"]))
            if got >= {"SF", "SN", "SS"}:
                full += 1
            for k in ("SF", "SN", "SS"):
                if k not in got:
                    missing[k] += 1
    return ("Of the %d needs of the Stakeholder Needs Document, %d reach all of system functional, system non-functional and system specification requirements through their stakeholder requirement; %d have no system non-functional requirement, %d no system specification and %d no system functional requirement. "
            "A need with no non-functional requirement (for example 1.1.4 Get advice I can use, 1.1.5, 1.1.8, 1.2.1, 1.3.4, 1.4.2, 1.5.2) can be fully verified and still be unvalidated in the properties people notice: speed, readability, availability."
            % (total, full, missing["SN"], missing["SS"], missing["SF"]))


# --------------------------------------------------------------------------------------------- handover
HANDOVER_INTRO = ("The package is written for a reader who has never seen the project and has a clean computer. It is in the repository as docs/ch14/handover/HANDOVER.md (the same text, without the evidence) and every command below was run in the clean-machine check of Section 8.7. "
                  "The product is a pilot-stage web application for a small invited group on one computer; it is not a hosted public service.")

PREREQ = [
    ["Computer", "Windows 11 (tested); Python 3.12 (tested on 3.12.10); about 250 MB of disk (repository with its history, virtual environment, bus index), about 1.3 GB with the language model", "yes"],
    ["Git, internet", "to clone, to install the pinned packages, to build the bus index, and for every plan (weather and routes)", "yes"],
    ["OpenRouteService key", "free, from openrouteservice.org; without it every distance is a labelled straight-line estimate", "recommended"],
    ["Ollama 0.40.19 and qwen2.5:1.5b", "free, about 1 GB; without it the explanation is the template's; the guardrail does not need it", "optional"],
]

INSTALL = [
    "`git clone https://github.com/sysen5151-fall2026/TEAM-6.git`, then `cd TEAM-6` (branch main).",
    "`python -m venv .venv`, then `.venv\\Scripts\\python -m pip install -r requirements.txt` (every package is pinned).",
    "`.venv\\Scripts\\python -m src.update_transit` builds the bus schedule index from the published TCAT feed (needs internet; the feed currently ends 2026-12-19).",
    "`.venv\\Scripts\\python -m unittest discover -s tests -t .` must end with OK; the number of tests and skips is in the clean-machine check.",
    "Optional: set the routing key (`$env:ORS_API_KEY = \"your-key\"`, or one line `ORS_API_KEY=your-key` in a file `.env`); optional: `ollama pull qwen2.5:1.5b` and `$env:ECOCOMMUTE_EXPLAINER = \"local\"`.",
]

OPERATE = [
    ["Create an invite", "`.venv\\Scripts\\python -m src.manage create-invite --label \"first group\"` (the code is shown once)"],
    ["Start", "`.venv\\Scripts\\python -m src.main_web`, then open http://127.0.0.1:5000. The start-up lines say whether the routing key, the bus index and the model were found"],
    ["Sign up and use", "Create an account with a user name, a password (6 or more characters) and the invite code; agree to take part. Plan: two places, what you have, leaving time; read the cards and \"Why this recommendation?\"; choose the way you took; look at Achievements and Garden"],
    ["Accounts", "`... src.manage users`, `set-password NAME`, `delete-user NAME`; a person can delete their own account and download their data on My account"],
    ["Back up and clear", "`... src.manage backup` (consistent copy in data\\backups\\), `cache-stats`, `clear-cache`"],
    ["Check the service", "`.venv\\Scripts\\python -m src.service_check http://127.0.0.1:5000 --minutes 60`"],
    ["Stop", "Ctrl+C. When the computer is off the service is off (DR-10)"],
]

DATA_DEPS = [
    ["Emission factors", "Compiled in: EPA GHG Emission Factors Hub, January 2025 (src/c0_2_reference_data/published_factors.py), tailpipe only; walk and bike 0 by assumption; scooter and carpool labelled placeholders", "When EPA publishes a new table: edit the file, re-review (docs/factor-review.md), re-run the suite. The version identifier on the page (epa-hub-2025-01) must change with the set", "A wrong factor changes every figure silently; a stale one is still labelled with its version"],
    ["Bus schedule", "TCAT GTFS feed downloaded by src.update_transit into data/tcat/tcat.sqlite (not in git: the terms of redistribution are not known)", "The current feed ends 2026-12-19; run the command whenever TCAT publishes a new feed. Assumes the feed's file layout does not change", "After the end date the bus card says there is no service and why; five transit tests skip if the index is missing. A changed layout fails the import with a message"],
    ["Routes and places", "OpenRouteService public API: 40 requests a minute, 2,000 a day on the free plan; answers kept in data/app.sqlite", "Automatic; assumes the host and paths of the service (they changed once, 2026-11-24, D-3)", "Refusal, a missing key or a changed host: labelled straight-line estimate for that way and a 60 s pause; pages stay fast but are estimates"],
    ["Weather", "Open-Meteo public API, no key; the current condition at the start place", "Automatic; assumes the free non-commercial terms continue", "No answer in 1 s: the recommendation says the weather rules were not applied"],
    ["Explanation text", "Ollama qwen2.5:1.5b on loopback (digest 65ec06548149), optional", "Pinned by name and digest; changing either means re-running the guardrail tests", "Absent, late or unchecked: the template sentence, labelled as such"],
    ["Accounts and trips", "data/app.sqlite, one file", "Back up before any change", "Losing the file loses every account and trip"],
]


def limits(R):
    A = R["activities"]
    s5, s6, s7 = (A[k]["stats"] for k in ("TC.5", "TC.6", "TC.7"))
    out = [
        ["More than about 8 simultaneous planners", "TC.7: %d of %d plans inside 3 s with 16 users (NC-2); TC.6: %d of %d with 8" % (s7["within_3s"], s7["n"], s6["within_3s"], s6["n"]), "Page still arrives with correct figures, up to %.1f s" % s7["max_s"], "Keep the pilot under 8 simultaneous planners, or run with the model off"],
        ["Routing service refuses, is down, or no key", "TC.5: %d of %d sequential pages were the labelled fallback" % (sum(r["estimate_page"] for r in A["TC.5"]["trials"]), len(A["TC.5"]["trials"])), "Straight-line estimate for that way, labelled; 60 s pause", "Check the key and the quota; treat the figure as an estimate"],
        ["Weather is the current condition at the start place", "DR-05", "The page says which weather was used", "Do not read it as the forecast for the trip hour"],
        ["Scooter and carpool factors are placeholders", "6.8; DR-06", "Labelled placeholder", "Do not quote them as measured"],
        ["Bus is the published timetable", "TR.13; DR in 2.1.15", "Says so; no live positions; no transfers", "A late bus is not shown"],
        ["The 30 s entry, the comprehension and feasibility ratings, the accessibility audit, the pilot results", "Section 7", "Not measured", "Run them in the pilot (Section 7)"],
        ["Group-size threshold 5, consent wording, 3 s target await the sponsor", "Section 7", "Built as written", "Confirm before the pilot"],
    ]
    return out


def model_trust(R):
    A = R["activities"]
    src = A["TC.11"]["explanation_sources"]
    cont = A["TC.11"]["containment"]
    n = sum(src.values())
    return [
        "**The model never speaks alone.** It rephrases one sentence the product has already calculated, it is off unless `ECOCOMMUTE_EXPLAINER=local` is set, and its text is shown only if a guardrail finds every figure, mode and comparison in it in the calculated result. In %d live plans of this chapter the page showed the model's wording in %d and the template's wording in %d (guardrail rejection, model late or unavailable)." % (n, src.get("model", 0), n - src.get("model", 0)),
        "**Do not trust, and the product does not show, the model's text when:** it arrives later than 2 s; the server is not loaded or not reachable; the reply is not text or not in the expected shape; any number, mode or comparison differs from the calculated one; the word \"estimate\" is dropped; it adds weather, a mode or a claim of saving. In each case the page shows the template sentence and the note under \"Why this recommendation?\" says who wrote it (`data-explainer` is `template`, `template-fallback` or `model`). All %d of %d scripted wrong replies of TC.11, covering these cases, were kept off the page." % (sum(not r["model_text_reached_page"] for r in cont), len(cont)),
        "**Do not trust the raw model.** In the recorded test of Chapter 11, 21 of 40 raw replies were wrong. Never remove the guardrail, never display a model reply that has not passed it, and re-run tests/test_c4_guardrail.py and tests/test_integration_ch13.py whenever the model name, its digest or Ollama's version changes.",
        "**What the guardrail cannot see:** tone, advice or causes that are not figures, modes or comparisons, and a kind of claim nobody listed. An unlisted claim could pass. The sentence is decision support, not a guarantee of savings or of route safety.",
        "**After a cold start** the model takes up to a minute to load; until the start-up line says `warm-up: ready` the template is used.",
        "**When the facts are missing** (weather unavailable, no routed distance) the sentence says so; a figure labelled \"estimate\" is an estimate whoever wrote the wording.",
    ]


def _clean():
    p = os.path.join(DATA, "clean_machine_check.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def clean_machine_text():
    c = _clean()
    if not c:
        return "The clean-machine check has not been recorded yet."
    return ("The steps of Sections 8.2 and 8.3 were run on %s in a new empty folder (a copy of the repository tree at the state of this chapter, without .git, caches, the data folder or any key file), with a new virtual environment and the pinned requirements. Table %%d records each step as it ran." % c["when"])


def clean_machine_rows():
    c = _clean()
    return [[s["step"], s["result"]] for s in c["steps"]] if c else []


def clean_machine_closing():
    c = _clean()
    if not c:
        return ""
    return ("%s What this does and does not show: it shows that the written steps work from nothing, on the machine of the team, including creating an invite, signing up with it, planning and confirming a trip; it does not show that they work on another machine or another operating system, "
            "and the folder was a copy of the working tree, not a git clone, because the chapter's changes were not yet committed (the previous chapter's clone check, docs/ch13/data/integration_results_fresh_clone.json, covers the clone step)." % c.get("note", ""))


# --------------------------------------------------------------------------------------------- support and disposal
SUPPORT_INTRO = ("The product is run by the team during the course and handed to whoever the sponsor names for the pilot. The support concept below names the maintainer in terms of roles, so that it survives a change of person; the person in each role today is the team's assignment.")

MAINTAINER = [
    ["Maintainer", "Technical Architecture Lead (Yiyang Zou)", "Owns the code, the pinned requirements and the model files; makes and tests every change (suite must pass); keeps the Innoslate model and the traceability table in step with the product"],
    ["Operator", "Project Manager (Luyu Chen)", "Starts and stops the service, creates invites and accounts, takes backups, runs the availability check, watches the routing quota"],
    ["Data owner", "Sustainability Data and Analysis Lead (Yinping Yin)", "Owns the emission-factor set and the TCAT feed refresh; re-reviews a factor change before it ships"],
    ["Quality and risk owner", "Quality, Risk and Documentation Lead (Mingjie Fang)", "Keeps the risk register and this chapter's verification results; re-runs verification after a change (Section 9.1)"],
]

ROUTINE = [
    ["Refresh the bus schedule", "When TCAT publishes a feed; at the latest before 2026-12-19, then each term", "`python -m src.update_transit`; check the start-up line shows the new end date", "Start-up line; bus card appears"],
    ["Back up the database", "Daily during the pilot; before any change", "`python -m src.manage backup`", "A file appears in data\\backups\\"],
    ["Check the routing quota and key", "Weekly; after any routing complaint", "Look at the share of 'estimate' pages (`python -m src.manage cache-stats`); free plan 40 requests a minute, 2,000 a day", "Pages show routed distances"],
    ["Re-run the suite", "After any change and monthly", "`python -m unittest discover -s tests -t .`", "OK, none skipped"],
    ["Re-run verification (TC.1 to TC.11)", "After any change to C.1, C.2, C.3, C.4 or the factor set", "`python docs/ch14/verify/run_verification.py` (about 25 minutes)", "Results file; VCRM rebuilt from the model"],
    ["Review pins and licences", "Each term", "requirements.txt, Ollama and model digest, acquisition table of Chapter 13", "Table reviewed; suite passes"],
    ["Rotate invites and passwords", "Each cohort", "`revoke-invite`, `create-invite`, `set-password`", "Old code no longer works"],
    ["Check availability", "During the pilot, continuously", "`python -m src.service_check`", "Availability value"],
]

FAILURES_INTRO = ("The three failures most likely to reach a user, chosen from what actually happened in Chapters 11 to 14 and from the register (docs/risks.md), most likely first.")

FAILURES = [
    ["F-1", "The routing service refuses, is down or its host changes", "The free plan allows 40 requests a minute (TC.5: most sequential pages were already fallback); the host was retired once (D-3, 2026-11-24); TR.11", "Pages show \"estimate (straight line x detour factor)\" for the ways and distances look rounder", "Check the key and the quota; wait for the 60 s pause; confirm the host (ORS_BASE_URL); decide the paid plan before the pilot"],
    ["F-2", "The bus schedule index is out of date or missing", "The feed ends 2026-12-19 (TR.13); the index is not in git and each machine must build it", "The bus card says there is no service and why", "`python -m src.update_transit`; restart the server"],
    ["F-3", "The language model is absent, unloaded or slow", "First call after start is slower than the 2 s budget (D-1); the model server may not be running; the raw model is wrong in about half of cases and the guardrail then discards it (TC.5: 41 of 100 plans used the template)", "The sentence is the template's, and the note does not say \"Wording by the local language model\"", "Start Ollama, restart the server, wait for `warm-up: ready`; nothing else is needed, the product works without the model"],
]

DISPOSAL_INTRO = ("Retirement is the Company Sponsor's need 1.3.4. It is run by the Operator and signed by the Data owner. The order matters: export what the pilot is meant to keep, then delete what it is not.")

DISPOSAL = [
    ["Approved aggregates", "Export from src/c0_7_reporting (export_approved_aggregates)", "Keep: given to the sponsor", "Operator runs the export; the sponsor receives it; group sizes below 5 are suppressed"],
    ["Accounts and trips (personal data)", "data/app.sqlite and data/backups/*.sqlite", "Delete on retirement; a person's own data on request earlier", "`manage delete-user NAME` for each account, then delete the file and every backup; confirm with `manage users` before deleting"],
    ["Cached model outputs", "The place and route cache in data/app.sqlite; explanations are not stored", "Delete", "`manage clear-cache`, then delete the file. Explanations are computed per page and never written to disk"],
    ["Language-model artifacts", "Ollama's model store (qwen2.5:1.5b, digest 65ec06548149, 986 MB), the prompts (built from the template sentence only), the guardrail", "Remove the model from the machine; keep the guardrail code and its tests in the repository", "`ollama rm qwen2.5:1.5b`; uninstall Ollama if nothing else uses it"],
    ["Bus index and downloaded feed", "data/tcat/", "Delete (the feed's redistribution terms are unknown)", "Delete the folder"],
    ["Secrets", ".env, the routing key, data/roster.json", "Delete; revoke the key at the provider", "Operator"],
    ["Orphan routes", "/demo and /reset (DR-13)", "Remove from the code at retirement so no demonstration data can be created", "Maintainer"],
    ["Repository, model and reports", "GitHub, the Innoslate project, docs/", "Archive read-only; they contain no personal data", "Maintainer"],
]

# --------------------------------------------------------------------------------------------- as built
ASBUILT_INTRO = ("Model 11.7 is the as-built model. It keeps every entity of 11.6 and its text, adds the verification model of Sections 2 to 6, and closes the %d divergence records of Chapter 13 with a state on each entity they marked stale. "
                 "A designed requirement is never edited to match the product: where the two still differ, the entity carries both the divergence and its as-built state, and a decision record (DEC.n, ADR 0016) says which side was changed and why. The divergences were all accepted in Chapter 13; Chapter 14 adds the first one found by verification, NC-1, which was corrected in the product.")


def consistency_checks():
    import json as _j
    q = _j.load(open(os.path.join(DATA, "model_quality.json"), encoding="utf-8"))
    return [
        "**Requirement view and verification view.** Every verification requirement is traced from a requirement that exists (%d of %d), carries one method label (%d missing), and is verified by at least one Test Case (%d Test Cases without a verified requirement)." % (len(q["verification"]["vr_to_requirement"]), len(C.VRS), len(q["vr_missing_method"]), len(q["tc_missing_link"])),
        "**Architecture view and requirement view.** Every relationship has its inverse (%d broken traces); the physical architecture, the action model of Chapter 13 (INT.1 to INT.9) and the requirements were not edited, so the consistency Chapter 13 checked between them still holds." % len(q["broken_traces"]),
        "**Model and product.** The product's plan page now carries the factor version and the distance convention (DEC.2); the model's UC.1.11 and requirement 2.1.3 already said it should, so that divergence closed in the product's favour, not the model's.",
        "**Model and report.** The VCRM, the Test Suite and the results in this report are read back from the exported model 11.7; the file-level quality check reads the same file.",
    ]
