"""Single source of the Chapter 14 tables: results of the verification run, verdicts per verification requirement, the VCRM rows,
decision records, as-built reconciliation. Model builder 11.7 and the report builder both read this file, so they cannot disagree.

Nothing measured is typed here: every number is read from docs/ch14/data/verification_results.json (latest run) and
docs/ch14/data/verification_results_run1_before_correction.json (the first run, kept because the corrected activities are reported twice).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "docs", "ch13", "build"))
import criteria14 as C  # noqa: E402
import modelquery as MQ  # noqa: E402

DATA = os.path.join(ROOT, "docs", "ch14", "data")
VRS_BY_NUMBER = {v["number"]: v for v in C.VRS}
ACT_BY_ID = {a["id"]: a for a in C.ACTIVITIES}
MODEL_116 = os.path.join(ROOT, "docs", "model", "EcoCommute_11.6_C13_integration.xml")

SHORT = {  # one line of each success criterion for the VCRM (the full text is in criteria14.py and in Section 3)
    "6.1": "3 of 3 plans and confirmations: every card and every done page shows grams of CO2e and the difference from driving",
    "6.2": "50 of 50 sampled pages show factor source, factor version and distance convention",
    "6.3": "100 of 100 estimates equal the oracle to the nearest gram; 3 hand cases exact",
    "6.4": "full suite: 0 failures, 0 errors, 0 skipped; tests named for 2.1.2, 2.1.3, 2.1.10 ran and passed",
    "6.5": "lower 95% bound on P(page within 3 s) >= 0.90 for one user (100), 8 users (40) and 16 users (80)",
    "6.6": "60 of 60 pages say 'estimate' and name the route-data source, fallback pages name the straight-line estimate",
    "6.7": "weather call: lower bound on P(<= 1.2 s) >= 0.90 in 60 live calls; simulation 1000 runs >= 0.95 if credible",
    "6.8": "6 of 6 modes return the published factor with provenance, or a labelled placeholder",
}


def load(name="verification_results.json"):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)


def results():
    return load()


def run1():
    return load("verification_results_run1_before_correction.json")


def act(res, tc):
    return res["activities"][tc]


def req_name(number):
    ents, _ = MQ.load(MODEL_116)
    hits = [e for e in ents.values() if e["number"] == number and e["class"] == "Requirement"]
    return hits[0]["name"] if hits else ""


# ------------------------------------------------------------------------------------------------ verdicts
def vr_verdict(res, number):
    """('met' | 'not met', text) for a verification requirement, judged against the pre-registered rule of criteria14.py."""
    A = res["activities"]
    if number == "6.1":
        ok = A["TC.3"]["passed"] and A["TC.4"]["vr_6_1"]["cards_ok"] == A["TC.4"]["vr_6_1"]["cards"]
        t = "%d of %d confirmed plans showed grams and the difference; %d of %d cards of the 50 inspected pages carried both." % (
            sum(r["ok"] for r in A["TC.3"]["rows"]), len(A["TC.3"]["rows"]), A["TC.4"]["vr_6_1"]["cards_ok"], A["TC.4"]["vr_6_1"]["cards"])
    elif number == "6.2":
        r = A["TC.4"]["vr_6_2"]
        ok = r["pass_n"] == r["n"]
        t = "%d of %d pages carried source, version and convention (lower bound %.3f)" % (r["pass_n"], r["n"], r["lower_bound"])
        if not ok:
            t += "; missing: " + ", ".join("%s on %d pages" % (k, v) for k, v in r["missing_by_item"].items() if v)
    elif number == "6.3":
        r = A["TC.1"]["vr_6_3"]
        ok = r["pass_n"] == r["n"] and all(h["ok"] for h in r["hand_cases"])
        t = "%d of %d cases equal the oracle to the nearest gram; hand cases %s" % (r["pass_n"], r["n"], "exact" if all(h["ok"] for h in r["hand_cases"]) else "NOT exact")
    elif number == "6.4":
        r = A["TC.2"]
        ok = r["passed"]
        t = "%d tests, %d failures or errors, %d skipped" % (r["ran"], r["failures"], r["skipped"])
    elif number == "6.5":
        s = [A[k]["stats"] for k in ("TC.5", "TC.6", "TC.7")]
        ok = all(x["met"] for x in s)
        t = "; ".join("%s: %d of %d within 3 s, lower bound %.3f, p95 %.2f s" % (x["name"], x["within_3s"], x["n"], x["lower_bound"], x["p95_s"]) for x in s)
    elif number == "6.6":
        r = A["TC.4"]["vr_6_6"]
        ok = r["pass_n"] == r["n"]
        t = "%d of %d pages carried 'estimate' and a route-data source" % (r["pass_n"], r["n"])
    elif number == "6.7":
        p, mc, ks = A["TC.8"]["stats"], A["TC.9"]["stats"], A["TC.10"]["stats"]
        ok = A["TC.8"]["passed"] and (A["TC.9"]["passed"] or not ks["credible"])
        t = "product: %d of %d real forecasts within 1.2 s (lower bound %.3f); simulation: %d of %d runs within 1.2 s (lower bound %.3f); KS D=%.3f, p=%.3g, simulation %s" % (
            p["within"], p["n"], p["lower_bound"], mc["refdata_within"], mc["n"], mc["refdata_lb"], ks["ks_D"], ks["ks_p"], "credible" if ks["credible"] else "not credible")
    elif number == "6.8":
        r = A["TC.1"]["vr_6_8"]
        ok = r["pass_n"] == r["n"]
        t = "%d of %d modes returned the expected factor or a labelled placeholder" % (r["pass_n"], r["n"])
    else:
        raise KeyError(number)
    return ("met" if ok else "not met"), t


def vr_result(res, v):
    verdict, text = vr_verdict(res, v["number"])
    return {"verdict": verdict, "text": ("Met. " if verdict == "met" else "NOT MET. ") + text + "."}


def act_text(res, tc):
    """One line of what an activity found, built from its structured results (not from a stored string)."""
    a = res["activities"][tc]
    if tc == "TC.1":
        r, s = a["vr_6_3"], a["vr_6_8"]
        return "6.3: %d of %d cases equal the oracle to the nearest gram, hand cases %d of %d exact, largest difference %.3f g; 6.8: %d of %d modes return the expected factor or a labelled placeholder" % (
            r["pass_n"], r["n"], sum(h["ok"] for h in r["hand_cases"]), len(r["hand_cases"]), r["max_abs_diff_g"], s["pass_n"], s["n"])
    if tc == "TC.2":
        return "%d tests, %d failures or errors, %d skipped, %d s; the five modules that carry the tests of 2.1.2, 2.1.3 and 2.1.10 ran and passed" % (a["ran"], a["failures"], a["skipped"], round(a["seconds"])) if all(a["named_modules"].values()) else a["summary"]
    if tc == "TC.4":
        r2, r6, r1 = a["vr_6_2"], a["vr_6_6"], a["vr_6_1"]
        miss = ", ".join("%s on %d" % (k, v) for k, v in r2["missing_by_item"].items() if v)
        return "6.2: %d of %d pages carry source, version and distance convention%s; 6.6: %d of %d carry 'estimate' and a route-data statement; %d of %d cards carry grams and a difference" % (
            r2["pass_n"], r2["n"], (" (missing: %s)" % miss) if miss else "", r6["pass_n"], r6["n"], r1["cards_ok"], r1["cards"])
    return a["summary"]


def activity_result(res, tc):
    a = act(res, tc)
    text = act_text(res, tc)
    r1 = run1()
    if tc in ("TC.4", "TC.2") and tc in r1["activities"]:
        first = act_text(r1, tc)
        if first != text:
            text += " | First run, before the correction of Section 5.5: " + first
    return {"status": "Passed" if a["passed"] else "Failed", "text": text}


def vcrm_rows(res):
    rows = []
    for v in C.VRS:
        verdict, text = vr_verdict(res, v["number"])
        rows.append([v["number"], "%s %s" % (v["verifies"], C.TYPES[v["rtype"]]), v["method"], SHORT[v["number"]], ", ".join(v["activities"]), ("Met" if verdict == "met" else "NOT MET") + ": " + text])
    return rows


# ------------------------------------------------------------------------------------------------ non-conformances and decisions
def nonconformances(res):
    """Non-conformances found in the final run, and those found in the first run and corrected."""
    out = []
    r1 = run1()["activities"]
    first = r1["TC.4"]["vr_6_2"]
    final = res["activities"]["TC.4"]["vr_6_2"]
    if first["pass_n"] != first["n"]:
        out.append({"id": "NC-1", "vr": "6.2", "req": "2.1.3", "found": "First run of TC.4 (2026-12-02): %d of %d pages carried source, version and convention; missing: %s." % (
            first["pass_n"], first["n"], ", ".join("%s on %d" % (k, v) for k, v in first["missing_by_item"].items() if v)),
            "state": "Corrected in the product and re-verified" if final["pass_n"] == final["n"] else "Open"})
    for i, k in enumerate(("TC.5", "TC.6", "TC.7")):
        s = res["activities"][k]["stats"]
        if not s["met"]:
            out.append({"id": "NC-%d" % (len(out) + 1), "vr": "6.5", "req": "3.4.2.1", "found": "%s: %d of %d within 3 s, lower bound %.3f against 0.90; the slowest three took %s s." % (s["name"], s["within_3s"], s["n"], s["lower_bound"], ", ".join("%.2f" % x for x in s["slowest_5"][-3:])), "state": "Open"})
    return out


def decisions(res):
    """(number, name, text, [related entity numbers]) of the decision records added to model 11.7."""
    out = []
    ncs = nonconformances(res)
    n = 2
    for nc in ncs:
        if nc["id"] == "NC-1":
            out.append(("DEC.%d" % n, "Decision: correct the product, not requirement 2.1.3 (non-conformance NC-1)",
                        "Chapter 14 verification 6.2 found that the plan page showed the factor source but not the factor version or the distance convention that requirement 2.1.3 asks for (%s). "
                        "Decision: the requirement stays as written and the product was changed (plan page, src/c1_web_front_end), then TC.4 was run again (ADR 0016). A requirement is never reworded to match what was built." % nc["found"], ["2.1.3", "6.2"]))
        else:
            out.append(("DEC.%d" % n, "Decision: %s kept open and the requirement unchanged (non-conformance %s)" % (nc["req"], nc["id"]),
                        "%s Decision: requirement %s is not reworded and no waiver is claimed by the team; the condition is recorded as an open non-conformance with the mitigation in the report (Section 5.5) and carried into the handover as a known limit (ADR 0016)." % (nc["found"], nc["req"]), [nc["req"], "6.5"]))
        n += 1
    out.append(("DEC.%d" % n, "Decision: model 11.7 is the as-built baseline", "Model 11.7 is the as-built model of EcoCommute at the end of Chapter 14. Stale entities keep their original text and carry two closing paragraphs: the divergence of Chapter 13 and the as-built state of Chapter 14. "
                "No requirement and no stakeholder need is reworded; where the product and a requirement still differ the difference is a recorded divergence or non-conformance, not an edit (ADR 0016).", ["DEC.1"]))
    return out


AS_BUILT = {
    "DR-01": "Accepted. The plan-first flow is the as-built primary path; UC.1.2 to UC.1.4 survive in the command-line walking skeleton only. Requirement 2.1.1 is unchanged and its timed-entry measure does not match the built flow; the timed session has not been run (validation gap V-1, Chapter 14 Section 7).",
    "DR-02": "Accepted and re-verified in Chapter 14: C.4 is the optional local model behind the guardrail with the authoritative template; TC.11 re-ran the wrong-reply containment through the running product.",
    "DR-03": "Accepted. X.8 Local Model Server is part of the as-built context (model 11.6) and of the handover package as a prerequisite that may be absent.",
    "DR-04": "Accepted. The built settings are owned vehicles and time limits; requirement 2.1.5 is unchanged and is covered by the recommendation tests of the suite (TC.2).",
    "DR-05": "Accepted, stated as a limit in the handover: weather is the current condition at the start place, not the forecast for the trip hour.",
    "DR-06": "Accepted. The compiled-in EPA 2025 factor set is the factor store; scooter and carpool are labelled placeholders, checked by verification requirement 6.8.",
    "DR-07": "Accepted and measured in Chapter 14: concurrent dispatch with the name cache is the as-built plan path; its response time is verification requirement 6.5 (TC.5 to TC.7, TC.9).",
    "DR-08": "Accepted. The routing host and the geocoder path of the product replace the modeled ones; the live service is the OpenRouteService public API (ADR 0013).",
    "DR-09": "Accepted, still open: reporting exists as a module without an administrator page; recorded as validation gaps for needs 1.2.1 and 1.3.2 in Chapter 14 Section 7.",
    "DR-10": "Accepted, still open: the product runs on a team machine; availability, retirement and coarse-location handling are described in the handover (Section 8) and the disposal concept (Section 9) but not exercised.",
    "DR-11": "Still open: weekly and monthly totals sum all trips; no date windows are built.",
    "DR-12": "Still open: accessibility is checked by the automated subset of the suite only; no conformance audit or assistive-technology walkthrough has been done.",
    "DR-13": "Still open: the /demo and /reset routes trace to no use case; the disposal concept (Section 9) names /reset as an orphan route to remove at retirement.",
}


def quality_text():
    p = os.path.join(DATA, "model_quality.json")
    if not os.path.exists(p):
        return "File-level quality check pending."
    q = json.load(open(p, encoding="utf-8"))
    dbd = sum(1 for d in q["duplicates"] if d.get("by_design"))
    u = q["unverified"]
    return ("File-level checks on model 11.7 (docs/ch14/verify/model_quality.py): %d entities, %d relationships. Unnamed elements: %d. Duplicate names: %d, of which %d are the same name at different levels or views by design (system versus subsystem requirement, use case versus function, the two simulation scenarios) and %d are not. "
            "Broken traces (missing end or missing inverse): %d. Orphaned requirements: %d. Verification requirements without a method label: %d; without a trace to a requirement: %d; test cases without a verified requirement: %d. "
            "Leaf requirements with a verification requirement or test case: %d of %d (the other %d are verified by the tests of Chapter 13 and have no verification requirement in this chapter's scope)."
            % (q["entities"], q["relationships"], len(q["unnamed"]), len(q["duplicates"]), dbd, len(q["duplicates"]) - dbd, len(q["broken_traces"]), len(q["orphans"]), len(q["vr_missing_method"]), len(q["vr_missing_link"]),
               len(q["tc_missing_link"]), u["covered"], u["leaf_requirements"], u["leaf_requirements"] - u["covered"]))
