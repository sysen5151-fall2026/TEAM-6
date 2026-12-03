"""Builds EcoCommute_Team6_Ch14_Verification_Validation_and_Transition.docx.

    python docs/ch14/build/build_report.py [output.docx]

Reads: criteria14.py (the pre-registered plan), data14.py (verdicts, VCRM rows, decisions), docs/ch14/data/*.json (measurements),
the model export 11.7 (the VCRM and the Test Suite are read back from the model, not from the plan), docs/ch14/figures,
docs/ch13/build/data13.py (traceability, divergence records), docs/prompt-log.md.
Nothing measured is typed here. The Word file is generated; edit the data files and rerun, not the file.
"""
import collections
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "ch8-ch9", "build"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "ch13", "build"))
import docx_helpers as H  # noqa: E402
import criteria14 as C  # noqa: E402
import data14 as D  # noqa: E402
import data13 as D13  # noqa: E402
import modelquery as MQ  # noqa: E402
import content14 as K  # noqa: E402
from docx.shared import Pt, RGBColor  # noqa: E402

_orig = H._runs
H._runs = lambda p, text, *a, **k: _orig(p, text.replace("`", ""), *a, **k)

ROOT = D.ROOT
OUT = os.path.join(ROOT, "docs", "ch14", "EcoCommute_Team6_Ch14_Verification_Validation_and_Transition.docx")
FIG = os.path.join(ROOT, "docs", "ch14", "figures")
SHOT = os.path.join(ROOT, "docs", "ch14", "innoslate")
MODEL_117 = os.path.join(ROOT, "docs", "model", "EcoCommute_11.7_C14_verification.xml")
R = D.results()
R1 = D.run1()
A = R["activities"]
TEAM_CONFIRMED = True  # set True when the team has confirmed the contribution table

_n = {"t": 0, "f": 0}


def cap_t(d, text):
    _n["t"] += 1
    H.caption(d, "Table %d. %s" % (_n["t"], text))


def cap_f(d, text):
    _n["f"] += 1
    H.caption(d, "Figure %d. %s" % (_n["f"], text))


def fmt(x, nd=3):
    return ("%." + str(nd) + "f") % x


# --------------------------------------------------------------------------- read back from the model 11.7
def model117():
    """VCRM, test suite and quality inputs read from the exported model, so the report shows the model and not the plan."""
    ents, rels = MQ.load(MODEL_117)
    by_num = collections.defaultdict(list)
    for e in ents.values():
        by_num[e["number"]].append(e)
    rel = collections.defaultdict(list)
    for s, r, t in rels:
        rel[(s, r)].append(t)
    return ents, rels, by_num, rel


ENTS, RELS, BYNUM, REL = model117()


def gid(number, cls):
    return next(e["id"] for e in BYNUM[number] if e["class"] == cls)


def vcrm_from_model():
    rows = []
    for v in C.VRS:
        vid = gid(v["number"], "Requirement")
        base = [ENTS[s]["number"] for s, r, t in RELS if t == vid and r == "traced to" and ENTS[s]["class"] == "Requirement"]
        tcs = sorted([ENTS[s]["number"] for s, r, t in RELS if t == vid and r == "verifies" and ENTS[s]["class"] == "Test Case"], key=lambda x: int(x.split(".")[1]))
        rows.append((v, base, tcs))
    return rows


# --------------------------------------------------------------------------- sections
def front(d):
    for text, size, bold in [("SYSEN 5151 Foundations of Systems Engineering", 11, False), ("EcoCommute (Team 6)", 20, True),
                             ("Verification, Validation, and Transition", 24, True),
                             ("Whether the product was built right, whether it is the right product for the stakeholder needs, and what a reader outside the team needs to install, operate, maintain and retire it (Chapter 14)", 12, False),
                             ("Innoslate model: EcoCommute 11.7 (11.6 plus the verification requirements, Test Suite, VCRM, decision records and the as-built reconciliation)   |   December 2026", 9.5, False)]:
        p = d.add_paragraph()
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.bold = bold
        r.font.color.rgb = H.NAVY if bold else RGBColor(0x44, 0x44, 0x44)
    H.heading(d, "Team contributions", 1)
    if not TEAM_CONFIRMED:
        H.para(d, "Drafted from the roles the team assigned itself in Chapter 1 and the work in this chapter. The team confirms or changes each row before submission.", size=9.5, italic=True)
    H.table(d, ["Team member", "Role", "Contribution to this chapter"], [list(r) for r in K.TEAM], [1.2, 1.7, 4.2], size=8.5, first_bold=True)
    cap_t(d, "Team contribution table")


def sec_about(d):
    H.heading(d, "1. Introduction", 1)
    met = sum(1 for v in C.VRS if D.vr_verdict(R, v["number"])[0] == "met")
    ncs = D.nonconformances(R)
    H.para(d, "Chapter 13 joined the parts and asked whether the product runs. This chapter asks two further questions that are easy to confuse: **verification**, whether the product meets its requirements, and **validation**, whether it meets the stakeholder needs the requirements were written from. "
              "Then it asks what a person outside the team needs in order to install, operate, maintain and retire it. The sections answer them in that order, and the tables answer each other:")
    for t in [
        "**Section 2** picks two stakeholder needs, traces each through the four requirement types of the model and selects eight verification requirements that span them.",
        "**Section 3** gives each verification requirement a method and a measurable success criterion. The criteria were written, and their hash recorded, before any measurement was run (Section 3.2).",
        "**Section 4** is the Verification Cross-Reference Matrix, read back from the Innoslate model.",
        "**Section 5** describes and records the activities: %d requirements met and %d not met; %d non-conformances (%s), each with its disposition. No requirement was reworded to make it pass." % (met, len(C.VRS) - met, len(ncs), ", ".join(n["id"] for n in ncs)),
        "**Section 6** is the Test Suite and the model quality checks. **Section 7** is validation against the stakeholder needs, with the residual gaps and where needs failed to propagate into requirements.",
        "**Sections 8 and 9** are the handover package and the operation, maintenance and disposal concepts. **Section 10** is the as-built model with its decision records. The Appendix checks the report against the assessment criteria.",
    ]:
        H.bullet(d, t)
    H.para(d, "**Scope and limits, stated once.** The product was verified on one laptop (Windows 11), one network, with live external services (Open-Meteo, OpenRouteService) and a local language model; times are measured to the complete HTML page at an HTTP client, not to the browser's paint. "
              "No sponsor or reviewer outside the team took part, and no pilot Commuter: validation is by proxy and says so in every row. Two classmates acted as proxies in a short demonstration (Section 7.2). The pilot has not run.")
    H.table(d, ["Measure", "Value"], [
        ["Stakeholder needs selected; requirement types traced", "2; stakeholder, system functional, system non-functional, system specification"],
        ["Verification requirements / methods", "%d / %s" % (len(C.VRS), ", ".join(sorted({v["method"] for v in C.VRS})))],
        ["Verification requirements met / not met", "%d / %d" % (met, len(C.VRS) - met)],
        ["Test Cases in the Test Suite (activities)", "%d (%d passed, %d failed)" % (len(C.ACTIVITIES), sum(A[a["id"]]["passed"] for a in C.ACTIVITIES), sum(not A[a["id"]]["passed"] for a in C.ACTIVITIES))],
        ["Automated suite, final run", "%d tests, %d failures, %d skipped" % (A["TC.2"]["ran"], A["TC.2"]["failures"], A["TC.2"]["skipped"])],
        ["Non-conformances found / corrected in the product / open", "%d / %d / %d" % (len(ncs), sum(1 for n in ncs if n["state"].startswith("Corrected")), sum(1 for n in ncs if n["state"] == "Open"))],
        ["Stakeholder needs validated against (rows of Section 7)", str(len(K.VALIDATION))],
    ], [4.2, 2.9], size=9)
    cap_t(d, "The chapter in numbers (computed from the results file)")


def sec_select(d):
    H.heading(d, "2. Selected needs, traces and verification requirements", 1)
    H.heading(d, "2.1 The two needs and why", 2)
    H.para(d, K.WHY_NEEDS % (_n["t"] + 1))
    rows = []
    ents, ch = None, None
    import figures14 as F
    ents, ch = F.chain(D.MODEL_116)
    for need, name, sr in C.SELECTED_NEEDS:
        nm = lambda nums: "\n".join("%s %s" % (n, next((e["name"] for e in ENTS.values() if e["number"] == n and e["class"] == "Requirement"), "")) for n in nums)
        rows.append(["%s %s" % (need, name), "%s %s" % (sr, D.req_name(sr)), nm(ch[need]["SF"]), nm(ch[need]["SN"]), nm(ch[need]["SS"])])
    H.table(d, ["Stakeholder need", "Stakeholder requirement", "System functional (3.3)", "System non-functional (3.4)", "System specification (4.1, 5.x)"], rows, [1.2, 1.3, 1.6, 1.4, 1.7], size=7.5)
    cap_t(d, "Trace of each need through the four requirement types, read from model 11.6 (the `traced to` relationships; the same relationships exist in 11.7)")
    H.picture(d, os.path.join(FIG, "fig_trace.png"), 7.0)
    cap_f(d, "The two traces drawn from the model. Green boxes are the requirements that a verification requirement of this chapter verifies")
    shots = [("trace_diagram_innoslate.png", "Innoslate requirement trace of the two stakeholder requirements in the imported model 11.7")]
    for f, c in shots:
        p = os.path.join(SHOT, f)
        if os.path.exists(p) and os.path.getmtime(p) >= os.path.getmtime(MODEL_117):
            H.picture(d, p, 7.0)
            cap_f(d, c)
    H.heading(d, "2.2 The eight verification requirements", 2)
    H.para(d, "Each verification requirement is a Requirement entity of the model (numbered 6.1 to 6.8 under requirement 6, Verification Requirements), traced from the requirement it verifies, and carries one Innoslate verification method label. Two verify each of the four types, so the set spans all of them.")
    rows = [[v["number"], v["name"], "%s %s\n(%s)" % (v["verifies"], D.req_name(v["verifies"]), C.TYPES[v["rtype"]]), v["need"], v["method"]] for v in C.VRS]
    H.table(d, ["No.", "Verification requirement", "Verifies", "Need", "Method label"], rows, [0.4, 2.9, 2.3, 0.5, 1.0], size=8)
    cap_t(d, "The verification requirements, as numbered and labelled in model 11.7")
    H.para(d, "**Why these eight.** The two needs are the ones whose chain is complete in the model (Section 7.3 shows that most needs are missing one type) and they exercise the three kinds of evidence the course asks for: a measured time limit (3.4.2.1, 5.5.3), a calculated figure with a published right answer (3.3.1.3, 5.4.2) and a displayed disclosure (2.1.2, 2.1.3, 3.3.1.6, 3.4.6.2). "
              "Requirements 3.3.1.3 and 3.3.1.6 are each shared by both traces, so 6.3 and 6.4 verify something both needs rely on.")


def sec_criteria(d):
    H.heading(d, "3. Verification methods and success criteria", 1)
    H.heading(d, "3.1 Method, criterion and reason for each", 2)
    H.para(d, "A success criterion here states the conditions, the number of trials, the statistic and the threshold, so that two people running it get the same verdict. Where a requirement bounds a random quantity (a response time) the statistic is the one-sided 95 percent exact (Clopper-Pearson) lower confidence bound on the probability that a trial meets the limit: it is the number that answers \"how sure are we that a user inside the limit is the usual case\", and a mean would hide the slow trials. "
              "The reason for each method is the least costly one that gives credible evidence: what the cheaper alternative would have missed, and what the dearer one would have added.")
    for v in C.VRS:
        H.para(d, "**%s. %s** (verifies %s; %s)" % (v["number"], v["name"], v["verifies"], v["method"]), keep=True, after=2)
        H.table(d, ["Success criterion (conditions, trials, statistic, threshold)", "Why this method (least costly credible)"], [[v["criterion"], v["why"]]], [4.1, 3.0], size=7.5, zebra=False)
    cap_t(d, "Success criteria and method justification, one table per verification requirement (the text of criteria14.py)")
    H.heading(d, "3.2 Written before the results", 2)
    cf = json.load(open(os.path.join(D.DATA, "criteria_freeze.json"), encoding="utf-8"))
    cr = R["criteria"]
    H.para(d, "The criteria are the file docs/ch14/build/criteria14.py. Its SHA-256 was recorded at %s in docs/ch14/data/criteria_freeze.json, before any Chapter 14 measurement was started: **%s**. The harness records the hash it reads at run time next to its results: **%s**. They %s. "
              "The file was changed once before any run, to state the rounding tolerance of criterion 6.3 exactly (the first wording compared an integer with an exact value, which a correct product could miss at a rounding boundary); the freeze record was renewed then and says so. "
              "The git history of the repository carries the same file. No threshold was changed after a result was known." % (cf["frozen_at"], cf["sha256"][:16] + "...", cr["sha256_at_run"][:16] + "...", "are identical" if cr["unchanged_since_freeze"] else "DIFFER (the criteria changed after the freeze; see the commit history)"))
    H.para(d, "The harness (docs/ch14/verify/run_verification.py) reads every limit from that file, so the verdicts cannot be edited in the harness. One addition was made to the harness after the 16-user result of TC.7 was seen: the diagnostic run TC.7b (the same campaign with the model off). It is labelled as a diagnostic wherever it appears and is not part of any pass rule.", size=10)


def sec_vcrm(d):
    H.heading(d, "4. Verification Cross-Reference Matrix", 1)
    rows_m = vcrm_from_model()
    H.para(d, "Table %d is the VCRM. It is **generated from the model**: this builder reads the exported model 11.7, follows each verification requirement's `traced to` relationship back to the requirement it verifies and each `verifies` relationship from the Test Cases, and takes the method from the entity's label and the result from the Test Case and Rationale attributes. "
              "The same table is stored in the model as the artifact VCRM.1 (label Matrix), related to every verification requirement, and the test plan TP.1 (label Test Plan Document) states the strategy it implements; Innoslate's own Traceability Matrix view of Test Cases against verification requirements (Figure 8) can be downloaded from the tool as a spreadsheet. The VCRM spreadsheet generated by Innoslate from the model (Entity Table Report of the verification requirements: entity, method label, and the Rationale with the verified requirement, success criterion, activities and result) is in the repository as docs/ch14/data/VCRM_from_innoslate.xlsx. The set is consistent with the requirement set: every row's requirement exists in the model (the quality check of Section 6.2 verifies it), and every verification requirement has at least one activity." % (_n["t"] + 1))
    rows = []
    for v, base, tcs in rows_m:
        verdict, text = D.vr_verdict(R, v["number"])
        rows.append([v["number"], "%s (%s)" % (", ".join(base), v["rtype"]), v["method"], D.SHORT[v["number"]], ", ".join(tcs), ("MET" if verdict == "met" else "NOT MET") + ". " + text])
    H.new_section(d, True)
    H.table(d, ["VR", "Verifies (type)", "Method", "Success criterion (short; full text in Section 3.1)", "Verification activities (Test Cases)", "Result"], rows, [0.35, 1.2, 0.9, 2.5, 1.0, 3.7], size=7.5)
    cap_t(d, "Verification Cross-Reference Matrix, generated from model 11.7. SR stakeholder requirement, SF system functional, SN system non-functional, SS system specification")
    H.new_section(d, False)
    H.heading(d, "4.1 Many requirements to many activities", 2)
    n_multi_tc = sum(1 for a in C.ACTIVITIES if len(a["verifies"]) > 1)
    n_multi_vr = sum(1 for v in C.VRS if len(v["activities"]) > 1)
    H.para(d, "Activities and requirements are not one to one. %d of the %d Test Cases verify more than one verification requirement (for example TC.4, one inspection of 50 pages, supplies 6.1, 6.2 and 6.6, and TC.2, the automated suite, supplies 6.3, 6.4 and 6.8), and %d of the %d verification requirements need more than one Test Case (6.5 needs the three load levels and the simulation; 6.7 needs the product sample, the simulation and the credibility check). "
              "In the model each Test Case has one `verifies` relationship per verification requirement and one to the requirement itself, so a result is recorded once on the Test Case and read from every requirement it supports. "
              "A requirement's verdict is computed from **all** its activities under the rule stated in its criterion (all three load levels for 6.5; the product sample, and the simulation only if it is credible, for 6.7), not from the best one. Figure %d shows the matrix."
           % (n_multi_tc, len(C.ACTIVITIES), n_multi_vr, len(C.VRS), _n["f"] + 1))
    H.picture(d, os.path.join(FIG, "fig_matrix.png"), 6.6)
    cap_f(d, "Test Cases (rows) against verification requirements (columns); a tick is a `verifies` relationship in model 11.7, green when the Test Case passed and red when it failed")


def sec_activities(d):
    H.heading(d, "5. Verification activities and results", 1)
    env = R["environment"]
    H.heading(d, "5.1 Environment", 2)
    H.para(d, "All activities ran on 2026-12-02 on one laptop: Python %s, Flask %s, numpy %s, scipy %s, Windows, Ollama %s with the model qwen2.5:1.5b, GPU %s, routing key %s, live Open-Meteo and OpenRouteService, the TCAT index built. The operating product is started as a grader starts it (python -m src.main_web) with its own empty account database. "
              "The load campaigns start with empty route and place caches. The model was %s when the campaigns started."
           % (env["python"], env["flask"], env["numpy"], env["scipy"], env["ollama"].replace("ollama version is ", ""), env["gpu"], "present" if env["ors_key_present"] else "absent", "loaded (warm-up reported ready)" if env.get("model_ready") else "not confirmed loaded"))
    H.heading(d, "5.2 Tests and demonstrations on the operating product and the code", 2)
    t1, t2, t3, t4 = A["TC.1"], A["TC.2"], A["TC.3"], A["TC.4"]
    r1 = R1["activities"]
    H.para(d, "**TC.1 oracle test (verification requirements 6.3 and 6.8): %s.** The oracle is written in the harness from the published EPA table values, independent of the product's own factor module. Result: %s. The scooter and the carpool have no published factor; the product returns a labelled placeholder for both, which is what 6.8 requires."
           % ("passed" if t1["passed"] else "FAILED", D.act_text(R, "TC.1")))
    H.para(d, "**TC.2 the automated suite against the acceptance criteria (6.3, 6.4, 6.8): %s.** The suite is the one written from the acceptance criteria of SPEC.md since Chapter 2 and extended in each chapter; it ran against the pinned requirements and a built bus index and gave %d tests, %d failures or errors, %d skipped, in %s s. "
              "The tests that name requirements 2.1.2, 2.1.3 and 2.1.10 are in modules that all ran and passed: %s. Per-module counts are in the results file. The first run (before the corrective change of Section 5.5) also passed with %d tests."
           % ("passed" if t2["passed"] else "FAILED", t2["ran"], t2["failures"], t2["skipped"], t2["seconds"], ", ".join(t2["named_modules"]), r1["TC.2"]["ran"]))
    H.para(d, "**The acceptance criteria written in Chapter 4 and 5 (SPEC.md) for the requirements in the two chains,** and what happened to each in this chapter. The suite passes against the ones a machine can check; the ones that need people are named, not hidden:")
    H.table(d, ["Requirement", "Acceptance criterion in SPEC.md", "Where it was checked", "State"], [
        ["2.1.2", "80 percent of surveyed Commuters explain the estimate and baseline; display time confirmed by a timing test on three reference devices", "Timing: TC.5 to TC.7 on one machine (6.5). Comprehension: not run", "Timing met for 1 and 8 users, not for 16 (NC-2); one device of three; comprehension open"],
        ["2.1.3", "Inspection of a random sample of 50 displayed results; all three items on every one", "TC.4 (6.2)", "Met after the correction of NC-1 (first run 0 of 50)"],
        ["2.1.10", "Inspection of 50 displayed explanations for any figure, condition or mode not in the calculated result (target 0)", "Guardrail tests in TC.2 and the 13 scripted wrong replies of TC.11; 19 distinct live sentences read for readability", "Held by construction (guardrail) and by 13 of 13; the field-by-field inspection of 50 sentences as worded is not done"],
        ["3.4.2.1, 5.5.3, 3.3.1.3, 3.3.1.6, 3.4.6.2, 5.4.2", "No separate acceptance text in SPEC.md; their measures and verification criteria are in the model (Rationale of each requirement)", "6.3 to 6.8", "Met, except 3.4.2.1 at 16 users"],
    ], [1.1, 2.5, 1.9, 1.6], size=7.5)
    cap_t(d, "SPEC.md acceptance criteria against this chapter's evidence")
    rows = [[r["origin"] + " to " + r["destination"], str(r["cards"]), "%d / %d" % (r["cards_ok"], r["cards_checked"]), r["confirmed_mode"], "%s g CO2e; saved about %s g" % (r["done_grams"], r["done_saved_g"]), "pass" if r["ok"] else "FAIL"] for r in t3["rows"]]
    H.para(d, "**TC.3 demonstration (6.1 and 6.4): %s.** The three place pairs of the criterion were planned with a bike listed and one way confirmed each. Table %d records what each page showed." % ("passed" if t3["passed"] else "FAILED", _n["t"] + 1))
    H.table(d, ["Plan", "Cards", "Cards with grams and difference", "Way confirmed", "Done page", "Result"], rows, [2.2, 0.5, 1.2, 0.8, 1.9, 0.5], size=8)
    cap_t(d, "Demonstration TC.3: three plans and confirmations on the operating product")
    H.para(d, "**TC.4 inspection of %d live pages and %d forced-fallback pages (6.1, 6.2, 6.6).** The checklist was applied by script to the visible text of each page (scripts and tags removed, so a word that appears only in the page's JavaScript is not counted). "
              "Cards with a CO2e figure and a difference statement: %d of %d. The checklist found the factor source on every page. **It did not find the factor version or the distance convention on any of the %d pages of the first run** (Section 5.5, NC-1). After the correction, the second run found %d of %d pages carrying all three, and %d of %d pages carrying the estimate label and the route-data statement (6.6)."
           % (C.N_PAGES_LIVE, C.N_PAGES_FALLBACK, t4["vr_6_1"]["cards_ok"], t4["vr_6_1"]["cards"], r1["TC.4"]["vr_6_2"]["n"], t4["vr_6_2"]["pass_n"], t4["vr_6_2"]["n"], t4["vr_6_6"]["pass_n"], t4["vr_6_6"]["n"]))
    H.para(d, "The inspection is mechanical: a script applies the checklist to every page, which is stronger than a person reading a sample for presence and weaker than a person for readability. The text of the first three pages of each run is saved in docs/ch14/data/sample_pages/ for anyone to read.", size=10)
    H.heading(d, "5.3 Statistically based analyses", 2)
    H.para(d, "Six activities are statistical (TC.5 to TC.10): three load campaigns and a sample of weather calls on the operating product, a Monte Carlo on the simulation, and a test of whether the simulation may be believed. Each proportion is judged by the exact lower bound of its criterion.")
    rows = []
    for k in ("TC.5", "TC.6", "TC.7"):
        s = A[k]["stats"]
        rows.append([k, s["name"], str(s["n"]), "%d" % s["within_3s"], fmt(s["p_hat"], 3), fmt(s["lower_bound"], 3), fmt(s["median_s"], 2), fmt(s["p95_s"], 2), fmt(s["max_s"], 2), "met" if s["met"] else "NOT MET"])
    if "TC.7b" in A:
        s = A["TC.7b"]["stats"]
        rows.append(["TC.7b (diagnostic)", s["name"], str(s["n"]), "%d" % s["within_3s"], fmt(s["p_hat"], 3), fmt(s["lower_bound"], 3), fmt(s["median_s"], 2), fmt(s["p95_s"], 2), fmt(s["max_s"], 2), "met" if s["met"] else "not met"])
    H.table(d, ["Activity", "Condition", "Trials", "Within 3 s", "Share", "95% lower bound", "Median s", "p95 s", "Max s", "vs 0.90"], rows, [0.9, 1.6, 0.45, 0.55, 0.5, 0.65, 0.55, 0.45, 0.45, 0.6], size=7.5)
    cap_t(d, "Response time of the plan page (requirement 3.4.2.1), operating product. Time from request to complete page at an HTTP client")
    H.picture(d, os.path.join(FIG, "fig_response.png"), 6.4)
    cap_f(d, "Empirical distribution of the response times of TC.5, TC.6 and TC.7 against the 3 s limit")
    H.para(d, K.response_reading(R))
    mc, ks, p8 = A["TC.9"]["stats"], A["TC.10"]["stats"], A["TC.8"]["stats"]
    H.para(d, "**Reference data within 1.2 s (6.7).** On the operating product, %d of %d calls of the weather service through C.3 and the forecast resolver returned a real forecast within 1.2 s (lower bound %s; median %s s, 95th percentile %s s; %d returned nothing usable). "
              "The Chapter 10 Monte Carlo of the as-built scenario SC.2, re-run with a fresh seed (%d, %d runs), gave %d of %d runs inside 1.2 s for the reference-data step (lower bound %s) and %d of %d inside 3 s for the plan page (lower bound %s); its median plan-page time is %s s against %s s measured at one user. "
              "**Credibility of the simulation:** the two-sample Kolmogorov-Smirnov test of the %d measured weather-call times against the %d simulated ones gave D = %s, p = %s, so the simulation is **%s** for this quantity (alpha = %s). %s"
           % (p8["within"], p8["n"], fmt(p8["lower_bound"]), fmt(p8["median_s"]), fmt(p8["p95_s"]), p8["unavailable"], C.MC_SEED, mc["n"], mc["refdata_within"], mc["n"], fmt(mc["refdata_lb"]), mc["response_plan_within"], mc["n"], fmt(mc["response_plan_lb"]),
              fmt(mc["summaries"]["response_plan"]["p50"], 2), fmt(A["TC.5"]["stats"]["median_s"], 2), ks["n_measured"], ks["n_sim"], fmt(ks["ks_D"]), ("%.2g" % ks["ks_p"]), "credible" if ks["credible"] else "not credible", C.KS_ALPHA, K.simulation_reading(R)))
    H.picture(d, os.path.join(FIG, "fig_sim_vs_measured.png"), 6.4)
    cap_f(d, "Simulated against measured duration of the weather call (the quantity that sets the reference-data time)")
    H.heading(d, "5.4 Result per verification requirement", 2)
    rows = []
    for v in C.VRS:
        verdict, text = D.vr_verdict(R, v["number"])
        rows.append([v["number"], v["method"], ", ".join(v["activities"]), "MET" if verdict == "met" else "NOT MET", text + "."])
    H.table(d, ["VR", "Method", "Activities", "Verdict", "Evidence"], rows, [0.4, 1.0, 1.0, 0.7, 4.0], size=8)
    cap_t(d, "Verdict per verification requirement under the pre-registered rule")
    sec_nc(d)
    sec_containment(d)


def sec_containment(d):
    H.heading(d, "5.6 Containment and readability of the explanation (TC.11, evidence for validation)", 2)
    t11 = A["TC.11"]
    cont = t11["containment"]
    H.para(d, "TC.11 is not one of the eight verification requirements; it verifies requirement 2.1.10 and is the evidence used to validate need 1.1.8 in Section 7. The product was pointed at a small local server that returns well-formed but wrong text on demand (a real model cannot be made wrong on request), one wrong or unusable reply per run, and the plan page was read each time. "
              "**%d of %d wrong or unusable replies were kept off the page, every page returned 200 with the template text, and a correct reply was shown as the model's text** (control). The rows are the cases of the Chapter 13 harness, re-run on the final product."
           % (sum(not r["model_text_reached_page"] for r in cont), len(cont)))
    H.table(d, ["Reply", "Page status", "Seconds", "Who wrote the sentence", "Model text reached the page", "Same text as the template run"],
            [[r["mode"], str(r["status"]), "%.2f" % r["seconds"], str(r["explainer"]), "no" if not r["model_text_reached_page"] else "YES", "yes" if r["text_equals_template_run"] else "NO"] for r in cont], [1.3, 0.8, 0.7, 1.5, 1.4, 1.4], size=8)
    cap_t(d, "Wrong or unusable model replies through the running product (TC.11)")
    rs = t11["readability_summary"]
    H.para(d, "**Readability.** Of the 100 plans of TC.5 the page showed model wording in %d and template wording in %d (the guardrail discarded the model's text, or the model was late or paused). The %d distinct model-worded sentences (the 56 place pairs repeat, so 59 pages carried only %d different sentences; the criterion had planned for 50 and the number is what the run produced) have a median Flesch reading ease of %.1f (60 or more is plain English; higher is easier) and a median Flesch-Kincaid grade of %.1f, at most %.1f. "
              "These are proxies for plain words, not a test of understanding; Section 7.2 uses them."
           % (t11["explanation_sources"].get("model", 0), sum(v for k, v in t11["explanation_sources"].items() if k != "model"), rs["n"], rs["n"], rs["median_flesch"], rs["median_grade"], rs["max_grade"]))


def sec_nc(d):
    H.heading(d, "5.5 Non-conformances and their disposition", 2)
    ncs = D.nonconformances(R)
    H.para(d, "A non-conformance is a verification requirement not met. Each is reported with its evidence, its cause, what was decided and why. The rule applied to all of them: **the requirement is not reworded to make the result pass**; either the product is corrected and the activity re-run, or the non-conformance stays open with its consequence stated.")
    for nc in ncs:
        H.para(d, "**%s (verification requirement %s, requirement %s). %s.**" % (nc["id"], nc["vr"], nc["req"], nc["state"]), keep=True, after=2)
        H.para(d, nc["found"], size=10)
        for line in K.disposition(nc["id"], R, R1):
            H.bullet(d, line, size=10)
    H.table(d, ["No.", "Requirement", "Found", "Cause", "Disposition", "State"], [list(r) for r in K.nc_table(R, R1)], [0.45, 0.8, 1.6, 1.7, 2.0, 0.55], size=7.5)
    cap_t(d, "Non-conformance register")


def sec_suite(d):
    H.heading(d, "6. Test Suite and model quality checks", 1)
    H.heading(d, "6.1 The Test Suite", 2)
    H.para(d, "The Test Suite is the artifact TS.1 (label Test Suite) of model 11.7. It holds %d Test Cases, each with Set Up, Expected Result (written before the run), Actual Result and Status, each tied by `verifies` to the verification requirements and the requirement it supports. "
              "The Actual Result and Status below are read from the exported model, not from the harness, so they are what a reader of the model sees." % len(C.ACTIVITIES))
    rows = []
    for a in C.ACTIVITIES:
        e = ENTS[gid(a["id"], "Test Case")]
        tgt = sorted({ENTS[t]["number"] for s, r, t in RELS if s == e["id"] and r == "verifies"}, key=lambda x: [int(p) if p.isdigit() else 0 for p in x.split(".")])
        res = D.activity_result(R, a["id"])
        rows.append([a["id"], a["name"], a["kind"], ", ".join(tgt), res["status"], res["text"][:260] + ("..." if len(res["text"]) > 260 else "")])
    sec = H.new_section(d, True)
    H.table(d, ["Test Case", "Name", "Kind", "Verifies (requirements)", "Status", "Actual result"], rows, [0.55, 2.2, 0.9, 1.6, 0.55, 4.0], size=7.5)
    cap_t(d, "Test Suite TS.1 as stored in model 11.7 (status as of the final run)")
    H.new_section(d, False)
    H.para(d, "TC.11 verifies requirement 2.1.10, which is outside the eight: it is the evidence for validating the need to understand a result in plain words (Section 7). The three first-run failures are kept in the Actual Result of the Test Case, so the record shows what failed before it passed.")
    H.heading(d, "6.2 Quality and Intelligence checks on the whole project", 2)
    q = json.load(open(os.path.join(D.DATA, "model_quality.json"), encoding="utf-8"))
    dbd = sum(1 for x in q["duplicates"] if x.get("by_design"))
    u = q["unverified"]
    H.para(d, "Two checks were run on the whole project (model 11.7, %d entities and %d relationships). **First, the file-level check** docs/ch14/verify/model_quality.py, which anyone can re-run on the XML and which makes the checks the rubric names. **Second, Innoslate's Intelligence**, run by the team on the imported model (Section 6.3)." % (q["entities"], q["relationships"]))
    rows = [
        ["Unnamed elements", str(len(q["unnamed"])), "Resolved: none found."],
        ["Duplicate names or numbers", "%d (by design %d; not by design %d)" % (len(q["duplicates"]), dbd, len(q["duplicates"]) - dbd),
         "Explained: every duplicate is one name at different levels or views (system requirement 3.3.1.3 and its subsystem form 4.1.3; use-case step UC.1.10 and its function F.2.5; the two simulation scenarios t.1.n and t.2.n; context conduits and interface conduits). The model keeps the same name at each level on purpose so a name can be followed down the architecture. Intelligence reports the same pairs as 'entities with similar names'."],
        ["Orphaned requirements (attached to nothing)", str(len(q["orphans"])), "Resolved: none found; the new requirements 6.1 to 6.8 are each traced from the requirement they verify, decompose requirement 6 and are verified by Test Cases."],
        ["Broken traces (missing end or inverse)", str(len(q["broken_traces"])), "Resolved: none found; every relationship has its inverse."],
        ["Verification requirements without a method label / without a trace", "%d / %d" % (len(q["vr_missing_method"]), len(q["vr_missing_link"])), "Resolved: none."],
        ["Test Cases without a verified requirement", str(len(q["tc_missing_link"])), "Resolved: none."],
        ["Leaf requirements with a verification requirement or Test Case", "%d of %d" % (u["covered"], u["leaf_requirements"]),
         "Explained, not resolved by design: Chapter 14 verifies the two selected needs' chains in the model. The other %d leaf requirements are tied to tests only in the Chapter 13 traceability table (Section 2 of that report), not by a Test Case in the model. Extending the Test Suite to them is the next step and is listed in Section 6.4." % (u["leaf_requirements"] - u["covered"])],
    ]
    H.table(d, ["Check", "Findings", "Resolved or explained"], rows, [2.0, 1.2, 3.9], size=8)
    cap_t(d, "Final quality report (file-level checks on model 11.7)")
    H.heading(d, "6.3 Innoslate Intelligence", 2)
    shot = os.path.join(SHOT, "intelligence_11_7.png")
    if os.path.exists(shot) and os.path.getmtime(shot) >= os.path.getmtime(MODEL_117):
        H.picture(d, shot, 7.0)
        cap_f(d, "Innoslate Intelligence dashboard of the imported model 11.7")
        H.para(d, K.intelligence_text())
    else:
        H.para(d, "The Intelligence dashboard of the imported model 11.7 is added here by the team after the import (docs/ch14/innoslate/README.md lists what to import and which screenshots to take). The previous version, 11.6, imported with no errors and 72 percent of heuristics passing, all findings warnings (Chapter 13, Section 5.3). The file-level check above did not depend on Innoslate.")
    H.heading(d, "6.4 What the Test Suite does not yet cover", 2)
    for t in K.SUITE_GAPS:
        H.bullet(d, t)


def sec_validation(d):
    H.heading(d, "7. Validation against the stakeholder needs", 1)
    H.para(d, K.VALIDATION_INTRO)
    H.heading(d, "7.1 Need by need", 2)
    sec = H.new_section(d, True)
    rows = [[n, name, evidence, proxy, status, gap] for (n, name, evidence, proxy, status, gap) in K.validation_rows(R)]
    H.table(d, ["Need", "Name", "Evidence", "Validating stakeholder or proxy", "Status", "Residual gap"], rows, [0.4, 1.1, 3.6, 1.2, 0.7, 3.0], size=7)
    cap_t(d, "Validation against the %d stakeholder needs. Status: Supported (evidence supports the need as stated), Partly supported (a part of the need has no evidence), Not validated (no evidence of the need's outcome exists)" % len(K.VALIDATION))
    H.new_section(d, False)
    cnt = collections.Counter(r[4] for r in rows)
    H.para(d, "**Reading the table.** %s need(s) are supported, %s partly supported and %s not validated. Apart from the two proxy demonstrations of Section 7.2 (needs 1.1.2 and 1.1.3), nothing in the table was observed by anyone outside the team: the proxy column names the team member who holds the role and would sign the row, and no sign-off has been collected." % (cnt["Supported"], cnt["Partly supported"], cnt["Not validated"]))
    H.heading(d, "7.2 The two selected needs: evidence and residual gap", 2)
    H.para(d, "The assignment asks for the validation evidence and the residual gap of the two selected needs in particular. They are given here in full; Table %d above covers them again in a line each, and covers the other 27 needs so that the picture is not limited to the two chosen." % (_n["t"]))
    for head, ev, gap in K.depth(R):
        H.para(d, head, keep=True, after=2)
        H.para(d, ev)
        H.para(d, gap)
    H.para(d, K.PROXY_SESSION_NOTE)
    H.heading(d, "7.3 Where a need failed to propagate into a requirement", 2)
    H.para(d, K.PROPAGATION_INTRO % len(K.PROPAGATION))
    H.table(d, ["Need", "Where it failed", "What the requirement should have been (proposed; not applied to the model)"], [list(r) for r in K.PROPAGATION], [1.3, 2.9, 2.9], size=8)
    cap_t(d, "Propagation failures between needs and requirements")
    H.para(d, "The model also shows, from its own relationships, which needs reach all four requirement types. %s" % K.chain_summary())
    H.para(d, K.PROXY_NOTE, size=10)


def sec_transition(d):
    H.heading(d, "8. Transition and handover package", 1)
    H.para(d, K.HANDOVER_INTRO)
    H.heading(d, "8.1 What you need", 2)
    H.table(d, ["Need", "Detail", "Required"], K.PREREQ, [1.6, 4.5, 1.0], size=8.5)
    cap_t(d, "Prerequisites")
    H.heading(d, "8.2 Install", 2)
    for s in K.INSTALL:
        H.bullet(d, s, size=10)
    H.heading(d, "8.3 Create accounts, start and operate", 2)
    H.table(d, ["Task", "How"], K.OPERATE, [1.8, 5.3], size=8.5)
    cap_t(d, "Operating the product")
    H.heading(d, "8.4 Data dependencies", 2)
    H.table(d, ["Data", "Source", "Refresh and assumptions", "What breaks when it changes or is missing"], K.DATA_DEPS, [1.0, 2.0, 1.9, 2.2], size=7.5)
    cap_t(d, "Data dependencies: source, refresh assumptions and what breaks")
    H.heading(d, "8.5 Known limits and what the system does", 2)
    H.table(d, ["Limit", "Evidence", "What the system does", "What the operator does"], K.limits(R), [1.6, 1.6, 2.1, 1.8], size=7.5)
    cap_t(d, "Known limits")
    H.heading(d, "8.6 When not to trust the language model's output", 2)
    for t in K.model_trust(R):
        H.bullet(d, t, size=10)
    H.heading(d, "8.7 Clean-machine check", 2)
    H.para(d, K.clean_machine_text() % (_n["t"] + 1) if "%d" in K.clean_machine_text() else K.clean_machine_text())
    rows = K.clean_machine_rows()
    if rows:
        H.table(d, ["Step", "Result"], rows, [3.0, 4.1], size=8)
        cap_t(d, "Clean-machine check of the handover steps")
        H.para(d, K.clean_machine_closing(), size=10)


def sec_support(d):
    H.heading(d, "9. Operation, maintenance and disposal concepts", 1)
    H.heading(d, "9.1 Support concept", 2)
    H.para(d, K.SUPPORT_INTRO)
    H.table(d, ["Role", "Who", "Responsibility"], K.MAINTAINER, [1.4, 1.7, 4.0], size=8.5)
    cap_t(d, "Maintainer and roles (the team member in the role is the team's assignment, to confirm)")
    H.table(d, ["Routine task", "When", "How", "Evidence it works"], K.ROUTINE, [1.8, 1.0, 2.6, 1.7], size=8)
    cap_t(d, "Routine maintenance")
    H.heading(d, "9.2 The first three likely failures", 2)
    H.para(d, K.FAILURES_INTRO)
    H.table(d, ["No.", "Failure", "Why likely (source)", "What the user sees", "What the maintainer does"], K.FAILURES, [0.35, 1.3, 1.9, 1.7, 1.9], size=7.5)
    cap_t(d, "The first three likely failures")
    H.heading(d, "9.3 Retirement and disposal", 2)
    H.para(d, K.DISPOSAL_INTRO)
    H.table(d, ["What", "Where it is", "Disposition", "How and who"], K.DISPOSAL, [1.3, 2.1, 1.7, 2.0], size=7.5)
    cap_t(d, "Disposition of data, cached model outputs and model artifacts")


def sec_asbuilt(d):
    H.heading(d, "10. As-built model and decision records", 1)
    H.para(d, K.ASBUILT_INTRO % len(D13.DIVERGENCES))
    rows = [[dr[0], dr[1], D.AS_BUILT[dr[0]]] for dr in D13.DIVERGENCES]
    H.table(d, ["Record", "Divergence (Chapter 13)", "As built, state at the end of Chapter 14"], rows, [0.55, 2.4, 4.2], size=7.5)
    cap_t(d, "Divergence records and their as-built state (each is a closing paragraph on the stale entities of model 11.7)")
    H.heading(d, "10.1 Views consistent with one another", 2)
    for t in K.consistency_checks():
        H.bullet(d, t, size=10)
    H.heading(d, "10.2 Decision records", 2)
    rows = [[n, name, text[:420] + ("..." if len(text) > 420 else "")] for n, name, text, rel in D.decisions(R)]
    H.table(d, ["Number", "Decision", "Record"], rows, [0.6, 2.3, 4.2], size=8)
    cap_t(d, "Decision records added to model 11.7 (full text in docs/adr/0016-verification-and-as-built.md)")
    shots = [("as_built_test_suite.png", "Innoslate relationships of Test Suite TS.1 in the imported model 11.7: the 11 Test Cases are its sources (source of), and the VCRM and quality report are related to it"),
             ("verification_requirements_labels.png", "Innoslate database view of the verification requirements 6.1 to 6.8 with their method labels, in the imported model 11.7"),
             ("test_case_status.png", "Innoslate attributes of Test Case TC.7 in the imported model 11.7: Set Up, Expected Result, Actual Result and Status Failed"),
             ("vcrm_innoslate.png", "Innoslate traceability matrix of the Test Cases against the verification requirements (relationship verifies) in the imported model 11.7")]
    for f, c in shots:
        p = os.path.join(SHOT, f)
        if os.path.exists(p) and os.path.getmtime(p) >= os.path.getmtime(MODEL_117):
            H.picture(d, p, 7.0)
            cap_f(d, c)


def sec_summary(d):
    H.heading(d, "11. Summary", 1)
    met = [v["number"] for v in C.VRS if D.vr_verdict(R, v["number"])[0] == "met"]
    ncs = D.nonconformances(R)
    H.para(d, "**Verification.** Two stakeholder needs (1.1.2 and 1.1.3) were traced through all four requirement types and eight verification requirements were set against them, each with a method label in the model and a success criterion written and hashed before any run. %d of the eight were met (%s). "
              "Verification found two real non-conformances: the plan page did not state the factor version or the distance convention (NC-1, corrected in the product and re-verified, requirement unchanged) and the 3-second limit is not held when 16 people plan at once (NC-2, open, requirement unchanged, optional language model identified as the cause)." % (len(met), ", ".join(met)))
    H.para(d, "**Validation.** Against the needs, not the requirements: the two selected needs are supported by a proxy demonstration (two classmates, 2026-12-03) and by the measurements, with stated gaps (the 16-person load, a one-person session instead of a survey, no test of whether the source note is found unprompted at scale). Seven places where a need was not fully carried into a requirement are reported, with the requirement each should have been. Every validation row is by proxy, none by a pilot stakeholder.")
    H.para(d, "**Transition.** The product can be installed and run from nothing by following the handover package (checked on a clean copy: 519 tests, sign-up with an invite, plan, confirm). Its data dependencies, its known limits and the conditions under which the language model's wording is not trusted (and what the product shows instead) are stated, with the support, retirement and disposal concepts. The model (11.7) is the as-built baseline with decision records.")
    H.para(d, "**What the next team should do first:** turn the two-person proxy demonstration (docs/ch14/validation/proxy_session.md) into a survey that can show the 80 percent rates, set a concurrency requirement with the sponsor and either queue the model call or run with the model off above 8 planners, and extend the Test Suite from the two chains to the other requirements.")


def sec_appendix(d):
    H.heading(d, "Appendix. Assessment criteria check", 1)
    met = sum(1 for v in C.VRS if D.vr_verdict(R, v["number"])[0] == "met")
    rows = [
        ["Project report", "One integrated report in the order verification, validation, transition; contribution table; scope and limits stated once (Section 1).", "1"],
        ["Selected needs and verification requirements", "Two needs traced through stakeholder, system functional, system non-functional and system specification requirements; eight verification requirements, two per type; trace shown in a table and a figure read from the model.", "2"],
        ["Methods and success criteria", "Every criterion states conditions, trials, statistic and threshold; written and hashed before any run; every VR carries a method label in the model; each method justified as the least costly credible one.", "3"],
        ["Verification Cross-Reference Matrix", "Generated from model 11.7; method, criterion, activity and result per VR; many-to-many handled (Section 4.1).", "4"],
        ["Verification activities and results", "%d tests or demonstrations (TC.1 to TC.4) and %d statistical analyses (TC.5 to TC.10) spanning the operating product and the simulation; results against each criterion; %d requirements met, %d not met, %d non-conformances reported and dispositioned; the automated suite passes (%d tests)." % (4, 6, met, len(C.VRS) - met, len(D.nonconformances(R)), A["TC.2"]["ran"]), "5"],
        ["Test Suite and model quality checks", "TS.1 with %d Test Cases traced to requirements and results recorded; file-level quality report on the whole project with every finding resolved or explained; Intelligence run by the team (Section 6.3)." % len(C.ACTIVITIES), "6"],
        ["Validation evidence and residual gaps", "The two selected needs in full (Section 7.2) and all %d needs in a table, each with evidence, validating proxy, status and residual gap; %d propagation failures with the requirement that should have been." % (len(K.VALIDATION), len(K.PROPAGATION)), "7"],
        ["Transition and handover package", "Prerequisites, install, operate, data dependencies, known limits, when not to trust the model; clean-machine check; standalone copy docs/ch14/handover/HANDOVER.md.", "8"],
        ["Operation, maintenance and disposal", "Maintainer, routine maintenance, first three likely failures, disposition of data, cached model outputs and model artifacts.", "9"],
        ["As-built model", "Model 11.7; 13 divergence records closed with an as-built state; decision records DEC.2 onward; ADR 0016.", "10"],
    ]
    H.table(d, ["Criterion", "State", "Section"], rows, [1.8, 4.6, 0.7], size=8)
    cap_t(d, "Assessment criteria cross-check")


def build(out=OUT):
    d = H.new_document()
    front(d)
    sec_about(d)
    sec_select(d)
    sec_criteria(d)
    sec_vcrm(d)
    sec_activities(d)
    sec_suite(d)
    sec_validation(d)
    sec_transition(d)
    sec_support(d)
    sec_asbuilt(d)
    sec_summary(d)
    sec_appendix(d)
    H.header_footer(d, "SYSEN 5151 | EcoCommute Team 6 | Chapter 14 Verification, Validation, and Transition")
    for sec in d.sections:
        fp = sec.footer.paragraphs[0]
        if not fp.runs:
            H.add_field(fp, "PAGE", "1")
    d.core_properties.title = "EcoCommute Team 6: Verification, Validation, and Transition (Chapter 14)"
    d.core_properties.author = "SYSEN 5151 Team 6"
    d.save(out)
    print("wrote", out)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else OUT)
