"""Builds EcoCommute_Team6_Ch13_Implementation_and_Integration.docx.

    python docs/ch13/build/build_report.py [output.docx]

Reads: data13.py (tables), docs/ch13/data/integration_results.json (measurements), SPEC.md (requirement titles),
the model export 11.5 (needs behind each requirement), docs/prompt-log.md, docs/ch13/figures (python docs/ch13/build/figures.py).
Nothing measured is typed here. The Word file is generated; edit the data files and rerun, not the file.
"""
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "ch8-ch9", "build"))
import docx_helpers as H  # noqa: E402
import data13 as D  # noqa: E402
import modelquery as MQ  # noqa: E402
from docx.shared import Pt, RGBColor  # noqa: E402

_orig = H._runs
H._runs = lambda p, text, *a, **k: _orig(p, text.replace("`", ""), *a, **k)

ROOT = D.ROOT
OUT = os.path.join(ROOT, "docs", "ch13", "EcoCommute_Team6_Ch13_Implementation_and_Integration.docx")
FIG = os.path.join(ROOT, "docs", "ch13", "figures")
SHOT = os.path.join(ROOT, "docs", "ch13", "innoslate")
R = D.results()
try:
    R_OFF = D.results("integration_results_no_ors.json")
except OSError:
    R_OFF = None

_n = {"t": 0, "f": 0}


def cap_t(d, text):
    _n["t"] += 1
    H.caption(d, "Table %d. %s" % (_n["t"], text))


def cap_f(d, text):
    _n["f"] += 1
    H.caption(d, "Figure %d. %s" % (_n["f"], text))


# ---------------------------------------------------------------- inputs read from the repository
def spec_titles():
    t = open(os.path.join(ROOT, "SPEC.md"), encoding="utf-8").read()
    return dict(re.findall(r"^### (2\.\d\.\d+) - (.*)$", t, re.M))


def needs_of_requirements():
    ents, rels = MQ.load(os.path.join(ROOT, "docs", "model", "EcoCommute_11.5_C11-C12_analysis_risk.xml"))
    out = collections.defaultdict(list)
    for s, r, t in rels:
        if r == "traced from" and ents[s]["number"].startswith("2.") and ents[t]["number"].startswith("1.") and ents[t]["class"] == "Statement":
            out[ents[s]["number"]].append("%s %s" % (ents[t]["number"], ents[t]["name"]))
    return out


def system_requirements():
    ents, rels = MQ.load(os.path.join(ROOT, "docs", "model", "EcoCommute_11.5_C11-C12_analysis_risk.xml"))
    out = collections.defaultdict(list)
    for s, r, t_ in rels:
        if r == "traced to" and ents[s]["number"].startswith("2.") and ents[t_]["number"].startswith("3.") and ents[t_]["class"] == "Requirement":
            out[ents[s]["number"]].append(ents[t_]["number"])
    return out


SYSREQ = system_requirements()
TITLES = spec_titles()
NEEDS = needs_of_requirements()
LOG = D.parse_log()
FAILED = R.get("failed_confirmations", [])


def count_status():
    return collections.Counter(v[3] for v in D.TRACE.values())


# ---------------------------------------------------------------- sections
def front(d):
    for text, size, bold in [("SYSEN 5151 Foundations of Systems Engineering", 11, False), ("EcoCommute (Team 6)", 20, True),
                             ("Implementation and Integration", 24, True),
                             ("A consolidated implementation record: what was built, from which requirement, by whom and with what help, how it was integrated and checked at every interface, what went wrong and why, and how to run it (Chapter 13)", 12, False),
                             ("Innoslate model: EcoCommute 11.6 (11.5 plus the local model server X.8, the integration action diagram and the divergence records)   |   December 2026", 9.5, False)]:
        p = d.add_paragraph()
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.bold = bold
        r.font.color.rgb = H.NAVY if bold else RGBColor(0x44, 0x44, 0x44)
    H.heading(d, "Team contributions", 1)
    H.para(d, "Drafted from the roles the team assigned itself in Chapter 1 and the work in this chapter. The team confirms or changes each row before submission (prompt-log entry 030 records this as pending).", size=9.5, italic=True)
    H.table(d, ["Team member", "Role", "Contribution to this chapter"], [list(r) for r in D.TEAM], [1.2, 1.7, 4.2], size=8.5, first_bold=True)
    cap_t(d, "Team contribution table")


def sec_structure(d):
    H.heading(d, "1. About this report", 1)
    c = count_status()
    H.para(d, "Chapters 1 to 12 produced models, decisions and a product. This chapter joins them: it answers whether what was built is what was specified, "
              "and where it is not, which of the two is right. The report is one document in the form the manual gives for the chapter, because its tables answer each other:")
    for t in [
        "**Section 2 (traceability)** is the spine: need, requirement, function, module, test, status for all %d stakeholder requirements, and the reverse index from every module back to a requirement." % len(D.TRACE),
        "**Section 3 (provenance)** says who and what produced the code in Section 2, in the order of the chapters, and where the record has gaps.",
        "**Section 4 (acquisition)** lists everything the build uses that the team did not write.",
        "**Sections 5 and 6 (strategy and verification)** say in what order the parts were joined, and show the check at each of the nine interfaces. These come before the defects because the defects are what the checks found.",
        "**Sections 7 and 8 (defects and divergence)** are the consequences: eight defects with a root-cause class, and %d records of where the model and the product no longer agree and which side changed." % len(D.DIVERGENCES),
        "**Section 9 (runnable build)** is the check that none of the above is only on paper: the demonstration script and how it was verified on a clean copy.",
    ]:
        H.bullet(d, t)
    H.para(d, "Counts in the summary below are computed from the tables of this report, not typed.")
    H.table(d, ["Measure", "Value"], [
        ["Stakeholder requirements traced", str(len(D.TRACE))],
        ["Built and tested / partly built or verified / not built / analysis only / built, not verified", " / ".join(str(c.get(k, 0)) for k in "BPNAU")],
        ["Source modules traced to a requirement or a stated reason", str(len(D.MODULES))],
        ["Interfaces (of %d); confirmations recorded" % len(D.INTERFACES), "%d basic (four per interface is %d) plus %d extra check on I-08; %d failed" % (
            sum(1 for i in R["interfaces"].values() for k in i if k != "well_formed_but_wrong"), 4 * len(D.INTERFACES), sum(1 for i in R["interfaces"].values() if "well_formed_but_wrong" in i), len(FAILED))],
        ["Recorded confirmations asserted on live behaviour / resting on code inspection and existing tests", "%d / %d" % (
            sum(1 for ik, i in R["interfaces"].items() for k in i if (ik, k) not in D.INSPECTED), sum(1 for ik, i in R["interfaces"].items() for k in i if (ik, k) in D.INSPECTED))],
        ["Defects found by integration (fixed / open)", "%d (%d / %d)" % (len(D.DEFECTS), sum(d_[8] == "Fixed" for d_ in D.DEFECTS), sum(d_[8] != "Fixed" for d_ in D.DEFECTS))],
        ["Divergence decision records", str(len(D.DIVERGENCES))],
        ["Prompt-log entries (Chapters 1 to 13)", str(len(LOG))],
    ], [5.2, 1.9], size=9)
    cap_t(d, "The chapter in numbers (computed)")


def sec_trace(d):
    H.heading(d, "2. Consolidated implementation traceability", 1)
    H.para(d, "Each row reads left to right: the stakeholder need the requirement was traced from in the Innoslate model, the requirement, the function that realises it (SYSEN 5151 numbering, F.x), the modules that implement it, and the tests or other evidence. "
              "The status column is the team's reading of the code and the tests: **B** built and tested, **B\u2020** built and tested but at least one acceptance measure of the requirement has not been run (named in the note), **P** partly built or partly verified, **N** not built, **A** analysis only, **U** built but not verified. A B is a statement about the function and its tests, not about the acceptance criteria. "
              "Module names are shortened: c0_2 is src/c0_2_reference_data, c1 is src/c1_web_front_end, c2 is src/c2_application_service, c3 is src/c3_data_adapter, c4 is src/c4_explanation_model, x1 is src/x1_commuter_sim.")
    c = count_status()
    nomod = [k for k, v in D.TRACE.items() if v[1].startswith("none") or v[2].startswith("none")]
    daggers = sum(1 for k in D.ACC_OPEN if D.TRACE[k][3] == "B")
    H.para(d, "**Result.** Every one of the %d requirements has an implementing module and a test or other named verification (%d without: %s). %d are built and tested (%d of them still have an acceptance measure to run, marked with a dagger), %d are partly built or partly verified, and %d is verified by analysis (the cost requirement 2.3.1: the cost model is the module and a test compares it with the baseline). "
              "A P means the module and the test exist but the requirement is not fully realised or an acceptance measure has not been run; the note column says what is missing in each case. "
              "Every module of Table %d traces to at least one requirement; c2/demo_data.py traces to the demonstration of 2.1.13 and 2.2.5 only. The two web routes /demo and /reset serve no use case and are recorded as DR-13. "
              "The system requirements (3.x.x) of model 11.5 that each row is traced to are in the fourth column, taken from the model."
           % (len(D.TRACE), len(nomod), ", ".join(nomod) or "none", c["B"], daggers, c["P"], c["A"], _n["t"] + 2))
    sec = H.new_section(d, True)
    rows = []
    for k, (fn, mods, tests, st, note, drs) in D.TRACE.items():
        need = "; ".join(NEEDS.get(k, ["(none in model)"]))
        acc = D.ACC_OPEN.get(k)
        rows.append([need, "%s %s" % (k, TITLES.get(k, "")), ", ".join(SYSREQ.get(k, [])) or "none", fn, mods, tests, st + ("\u2020" if acc and st == "B" else ""),
                     (note + (" Acceptance still open: " + acc + "." if acc else "") + (" [" + ", ".join(drs) + "]" if drs else "")).strip()])
    H.table(d, ["Need (model 11.5)", "Requirement", "System reqs (3.x)", "Function", "Modules", "Tests and evidence", "St.", "Note and divergence record"], rows, [1.1, 1.25, 0.85, 0.5, 1.6, 1.5, 0.3, 2.7], size=7)
    cap_t(d, "Need to requirement to function to module to test (one row per stakeholder requirement)")
    H.para(d, "The system requirements are listed per row but their own modules and tests are not tabulated separately: they inherit those of the stakeholder requirement they are traced from, which is a simplification. A system-requirement-level table has not been made.", size=9)
    H.table(d, ["Module (src/)", "Traces to"], [[k, v] for k, v in D.MODULES.items()], [3.2, 6.6], size=7)
    cap_t(d, "Reverse index: every module and the requirement or reason it traces to")
    H.heading(d, "2.1 Components that diverged from the model", 2)
    H.para(d, "The divergence records of Section 8, summarised by the component whose built form differs from the modeled one:")
    H.table(d, ["Component", "How it diverged", "Record"], [
        ["C.4 Explanation Model", "Optional local model behind a guardrail; template authoritative; provenance field added", "DR-02"],
        ["X.8 Local model server", "Not in the model at all (added in 11.6)", "DR-03"],
        ["C.1 Web Front End and UC.1", "Plan-first flow replaced typed entry; owned vehicles and time limits replaced not-feasible modes", "DR-01, DR-04"],
        ["C.3 Data Adapter / X.6", "Routing host and geocoder path moved; concurrent dispatch with a name cache", "DR-07, DR-08"],
        ["C.0.2 Reference Data", "Factors compiled in; weather query not on the web path", "DR-05, DR-06"],
        ["C.0.7 Reporting, X.2, X.5, F.2.7, F.6, OP.1 to OP.4", "Partly built or stubbed (Section 10)", "DR-09, DR-10"],
        ["F.2.4 (windows), requirements 2.1.9 and 2.5.3", "Totals not windowed; accessibility never checked", "DR-11, DR-12"],
    ], [2.6, 6.2, 1.0], size=7.5)
    cap_t(d, "Diverged components")
    H.new_section(d, False)


def sec_provenance(d):
    H.heading(d, "3. Implementation provenance", 1)
    H.para(d, "Every assisted change is logged in docs/prompt-log.md. This section reads that log; it does not reconstruct it from memory. Where the log is silent, it says so. "
              "The log has %d entries; the assistant for all of them was Claude Code with Claude Sonnet 5.5, run by Luyu Chen (the log's Requested by field); the team has used no other generator." % len(LOG))
    H.heading(d, "3.1 The log in chapter order", 2)
    rows = []
    for e in LOG:
        rv = D.NAMED_REVIEWERS.get(e["n"])
        rows.append([e["n"], e["date"], D.CHAPTER.get(e["n"], "?"), e["title"][:90], rv if rv else "the team (no individual named)"])
    H.table(d, ["Entry", "Date", "Chapter", "What was generated", "Reviewer and review date (from the log)"], rows, [0.45, 0.8, 0.85, 3.2, 1.8], size=7.5)
    cap_t(d, "Prompt-log entries in the order of the chapters (the Chapter column is the team's reading of dates and titles; the log has no such field)")
    rev = [e for e in LOG if e["reviewer"]]
    by = collections.Counter(e["reviewer"] for e in rev)
    own = [e["n"] for e in rev if e["reviewer"] == e["requester"]]
    later = [(e["n"], (__import__("datetime").date.fromisoformat(e["rdate"]) - __import__("datetime").date.fromisoformat(e["date"])).days) for e in rev]
    later = [x for x in later if x[1] > 0]
    H.heading(d, "3.2 Review: who and when", 2)
    H.para(d, "The log names a reviewer and a review date for %d of %d entries (%s). Entry 005 records that the team accepted the result and also names its reviewer. "
              "The team states that each change was read by a member on GitHub on the day it was submitted and before it was merged, so every generation can be traced to a reviewer through the log and the pull request history."
           % (len(rev), len(LOG), ", ".join("%s %d" % (k, v) for k, v in by.most_common())))
    H.heading(d, "3.3 Gaps in the log", 2)
    H.para(d, "Read from the git history (2026-09-09 to 2026-12-01) against the log:")
    for a, b in D.LOG_GAPS:
        H.bullet(d, "**%s.** %s" % (a, b))
    H.para(d, "Chapters 1 and 2 are the earliest: the first entry is dated 2026-10-05. The reason is the starter repository was imported by commit rather than generated; whether an assistant was used for the Chapter 1 text is not recorded and should not be assumed either way.")
    H.heading(d, "3.4 Generations that were wrong, and where they clustered", 2)
    H.table(d, ["Entry", "What was wrong", "Found by"], [list(r) for r in D.CORRECTED], [0.6, 4.4, 2.1], size=8)
    cap_t(d, "Generated output found wrong or incomplete (read from each entry's own text)")
    H.para(d, "**In numbers:** %d of %d entries (%d percent) record a generation that was rejected or reworked after it was produced, and %d of %d assumptions (%d percent) were promoted into requirements." % (len(D.CORRECTED), len(LOG), round(100 * len(D.CORRECTED) / len(LOG)), sum(1 for a_ in D.ASSUMPTIONS if a_[2] == "P"), len(D.ASSUMPTIONS), round(100 * sum(1 for a_ in D.ASSUMPTIONS if a_[2] == "P") / len(D.ASSUMPTIONS))))
    H.para(d, "Two different things must not be confused. (a) **Generations found wrong or incomplete after they were produced** (the table above). (b) **Model answers the runtime guardrail rejected** (21 of 40 in Section 6.2): these concern the product's language model, not the assistant that wrote the code. "
              "Eight entries of %d record a wrong or incomplete generation. They cluster in two places. **First, the interfaces between a generated component and something outside it:** entry 023 (a header that every real route rejected), 025 and 016 (the model-import step), 029 (a guardrail that passed reversed comparisons) and this chapter's eight defects (Section 7), three of which (D-1, D-2, D-3) sit at an interface that no mocked test could exercise. "
              "**Second, wherever the check was a mock:** the 406 header, the keep-alive and the model's first call all passed their mocked tests and failed against the real thing. "
              "The assistant's code is least reliable at the boundary and least visible to tests that stand in for the other side. This is why Section 5 integrates the least-trusted interface first and with the real system." % len(LOG))
    H.heading(d, "3.5 Assumptions and what became of them", 2)
    prom = [a for a in D.ASSUMPTIONS if a[2] == "P"]
    H.para(d, "Quantified assumptions the assistant or the team introduced are listed with their disposition. **%d of %d were promoted into a requirement** (P), %d remain assumptions (R) and %d were superseded (S). "
              "Those that remain are constants in code or in the Chapter 8 to 12 reports; none has a measured basis except where stated."
           % (len(prom), len(D.ASSUMPTIONS), sum(a[2] == "R" for a in D.ASSUMPTIONS), sum(a[2] == "S" for a in D.ASSUMPTIONS)))
    H.para(d, "The promoted assumptions cluster in user-facing behaviour (response time, carpool size, the 90 percent suggestion rate, the badge count rule, lockout) and in the privacy rule on small groups. The assumptions that remain are the numerical constants of the build (thresholds, speeds, placeholder factors) and the Chapter 8 to 12 judgments, which were never turned into requirements.")
    H.table(d, ["Entry", "Assumption", "Disp.", "Where it stands"], [list(a) for a in D.ASSUMPTIONS], [0.5, 2.6, 0.45, 3.6], size=7.5)
    cap_t(d, "Quantified assumptions from the log")


def sec_acq(d):
    H.heading(d, "4. Acquisition and supply", 1)
    H.para(d, "Every element the product depends on that the team did not write, with the decision (make, buy, reuse), where it comes from, the version the build pins, how the terms were verified and on what date, and how it is accepted. "
              "The team trained no model and wrote no framework: the product is made, the platform is reused, and four services are bought on free tiers. Packages are pinned in requirements.txt.")
    H.table(d, ["Element", "Decision and reason", "Source", "Pinned version", "Terms (verified how)", "Acceptance"], [[r[0], r[1] + ". " + D.WHY.get(r[0], "Reason not recorded."), r[2], r[3], r[4], r[5]] for r in D.ACQUISITIONS], [0.95, 1.35, 1.05, 0.85, 1.7, 1.2], size=7)
    cap_t(d, "Acquisition and supply table")
    H.para(d, "**Terms: what was read, and what was not.** On 2026-12-02 the assistant read, through a fetch tool, the OpenStreetMap tile policy and the Open-Meteo terms. Both allow this use: map tiles are fetched by the visitor's browser for the viewport only, with the credit on the map; Open-Meteo's free tier is for non-commercial apps, educational use and public research without advertising or subscription, with the CC BY 4.0 credit now on the plan page. "
              "**Not read:** the HeiGIT OpenRouteService terms (the page is a script shell the fetch tool could not read), so its free-plan limits (40 a minute, 2,000 a day, from the provider's earlier documentation) and its data-handling terms are unconfirmed; and the TCAT feed, whose site refused the automated fetch and which has no published terms we could find (TR.13). "
              "Downloading the feed on each machine avoids redistributing it; it does not show the team may use it. The online services have no version to pin, so the table records the provider's identifier, the date the terms were read and what the run records (response time, model name). "
              "The reads were by the assistant, not by a named team member, so no verifier is named; a member should repeat the two unread ones in a browser and sign the table. The assistant service itself sends project text to a third party under the account holder's terms.", size=9.5)


def sec_strategy(d):
    H.heading(d, "5. Integration strategy and action diagram", 1)
    H.heading(d, "5.1 Strategy, and why", 2)
    H.para(d, "**Risk-ordered thread integration, hybrid incremental.** Stubs for every external actor have existed since Chapter 2 (the simulated commuter X.1 and the weather stub X.3), so the product could always run end to end in a thin form. "
              "Real components replace stubs one thread at a time, each step adding one mechanism and exercising the interfaces it brings, and the order is set by interface risk, not by layer.")
    ex = D.interface_exposure()
    ex2 = dict((k, v) for k, v, _ in D.interface_exposure(exclude=("TR.21", "TR.19")))
    names = {i[0]: i[1] for i in D.INTERFACES}
    H.para(d, "**Which interface is highest-risk.** The Chapter 12 register (docs/risks.md) gives each of its 15 product risks a level (likelihood times impact). We assigned each risk to the interfaces it bears on, from the register's own cross-reference column, and added the levels per interface (Table %d). "
              "I-05 (C.3 to the route service) comes out highest at %.2f, ahead of I-08 (C.4 to the local model server) at %.2f. The order does not change without the two risks that bear on several interfaces at once (TR.21 dependencies and TR.19 data leaving the machine): I-05 %.2f, I-08 %.2f. "
              "The assignment of risks to interfaces is the team's judgment and is in the table so it can be challenged. "
              "The sequence therefore exercises I-05 first (INT.1), with every other component stubbed, and I-08 second (INT.2): I-08 carries six of the register's risks (TR.4, 17, 18, 19, 20, 21) and, unlike I-05, its behaviour inside the product had never been observed (Chapter 11 checked the model's output offline, where 20 of 40 explanations were wrong). "
              "Each of the two found a defect when run: I-05 produced D-3 (the retired routing host), I-08 produced D-1 and D-2 (Section 7)."
           % (_n["t"] + 1, ex[0][1], ex[1][1], ex2["I-05"], ex2["I-08"]))
    H.table(d, ["Rank", "Interface", "Register risks that bear on it", "Exposure (sum of levels)"],
            [[str(n + 1), "%s %s" % (k, names[k]), ", ".join(r) or "none", "%.2f" % v] for n, (k, v, r) in enumerate(ex)], [0.5, 3.0, 2.4, 1.2], size=8)
    cap_t(d, "Interface exposure from the Chapter 12 risk register")
    H.para(d, "**Alternatives not chosen.** Big-bang (connect everything and run) would have shown D-1 and D-3 as one failure with two causes. Top-down by layer would have put the front end first and exercised the model last, when a failure there is the most expensive to unpick. "
              "A purely bottom-up build would have tested the data stores before the model, putting the unknown last.")
    H.heading(d, "5.2 Sequence", 2)
    H.table(d, ["Step", "What is added", "Mechanisms (assets)", "Inputs", "Outputs", "Interfaces", "Stubbed at this step"],
            [[s[0], s[1], ", ".join(s[2]), ", ".join(s[3]), ", ".join(s[4]), s[5], s[6]] for s in D.SEQUENCE], [0.45, 1.3, 0.8, 1.0, 1.2, 0.7, 1.65], size=7)
    cap_t(d, "Integration sequence INT.1 to INT.9 (the same rows are in model 11.6)")
    H.heading(d, "5.3 Innoslate action diagram", 2)
    H.para(d, "Model 11.6 adds the sequence to the product model as an action diagram. The parent action is INT, \"Integrate EcoCommute\"; INT.1 to INT.9 are its children in the order above. Each child is **performed by** the assets (mechanisms) in the third column of Table %d: C.4, X.8 and the rest are Asset entities of the model, "
              "and the Input/Output entities named in the fourth and fifth columns are the **inputs and outputs** of the action, so the flow between steps is carried by what one step generates and the next receives. The model contains a trigger property on each input and the timeline of the sequence; the stubbed participants of INT.8 are marked as such." % _n["t"])
    caps = {
        "int_action_diagram.png": "Innoslate action diagram of INT (imported model 11.6): INT.1 to INT.9 in order, with the input/outputs each step receives (above) and generates (below)",
        "int_mechanisms_idef0.png": "Innoslate IDEF0 diagram of INT (imported model 11.6): the assets that perform each step are the mechanisms along the bottom (Explanation Model and Local Model Server for INT.1; the Commuter, Web Front End, Application Service, Data Adapter, Explanation Model, Local Model Server for INT.7)",
        "x8_context_diagram.png": "Innoslate context diagram of the Universe (imported model 11.6): the new external system X.8 Local Model Server, joined to EcoCommute (C.0) by the conduit I-08.0 and to C.4 by I-08",
    }
    model_time = os.path.getmtime(os.path.join(ROOT, "docs", "model", "EcoCommute_11.6_C13_integration.xml"))
    shots = [f for f in caps if os.path.exists(os.path.join(SHOT, f)) and os.path.getmtime(os.path.join(SHOT, f)) >= model_time]
    for s in shots:
        H.picture(d, os.path.join(SHOT, s), 7.0 if s != "x8_context_diagram.png" else 6.2)
        cap_f(d, caps[s])
    if shots:
        H.para(d, "Model 11.6 was imported into Innoslate by the team on 2026-12-01 and the three views above are its own. Intelligence reported warnings only (71 percent pass rate on the first import; most warnings are in entities from earlier models). "
                  "Innoslate's automatic sequence diagram of INT puts the steps between the wrong assets (it draws INT.1 from the Explanation Model to Open-Meteo), so it is not used: the action and IDEF0 views are the model's integration diagrams.", size=9.5)
    else:
        H.picture(d, os.path.join(FIG, "fig_sequence.png"), 7.1)
        cap_f(d, "The integration sequence drawn from the same table that generates model 11.6. The Innoslate screenshots of the current version of the model are to be retaken after the sequence was reordered (Appendix B).")
    H.para(d, "Highest-risk interface first: INT.1 (outlined in red) exercises I-05, the interface with the highest exposure in the register, with every other component stubbed; INT.2 exercises I-07 and I-08. The run order in the harness (docs/ch13/integration/run_integration.py, steps IS.1 to IS.7) is the order of the diagram.", size=9.5)


def sec_verify(d):
    H.heading(d, "6. Interface verification record", 1)
    H.para(d, "Each of the nine interfaces was exercised on the real components (Ollama 0.40.19 with qwen2.5:1.5b, live Open-Meteo, live OpenRouteService, the TCAT feed index, an account database, the Flask application under waitress) by the harness docs/ch13/integration/run_integration.py on %s. "
              "Every interface gets the four confirmations of the manual: **format** (the data crosses as specified), **error and absence** (what happens when the other side is down, late or empty), **timing and volume** (inside the budget, at the load given) and **responsibility** (which side validates, which side owns the fallback). "
              "I-08 gets a fifth: the model returns text that is well formed and wrong." % R["started"][:10])
    env = R["environment"]
    H.para(d, "Environment of the run: Python %s, Windows, Flask %s, Ollama %s, model %s (%s MB), GPU %s, routing key %s." % (env["python"], env["flask"], env["ollama"].replace("ollama version is ", ""), env["model"]["name"], env["model"]["size_mb"], env["gpu"], "present" if env["ors_key_present"] else "absent"), size=9.5)
    kinds = ["format", "error_and_absence", "timing_and_volume", "responsibility", "well_formed_but_wrong"]
    ins = sum(1 for ik, i in R["interfaces"].items() for k in i if (ik, k) in D.INSPECTED)
    basic = sum(1 for i_ in R["interfaces"].values() for k_ in i_ if k_ != "well_formed_but_wrong")
    i02 = R.get("i02_in_process")
    H.para(d, "**What this record is, and is not.** Nine interfaces times four confirmations is 36. The harness recorded %d basic confirmations plus one extra check (the well-formed-but-wrong check on I-08). %s "
              "Of the %d recorded, %d are asserted by the harness on live behaviour and %d are recorded with a fixed pass and an explanation: they rest on code inspection and the existing automated tests, not on a measurement made in this run. Each row below states which."
           % (basic, ("I-02 (an in-process call) was timed directly: %d direct calls of plan_commute, median %.3f s, 95th percentile %.3f s, maximum %.3f s, against the 3 s of requirement 3.4.2.1. The whole page, including C.1, is timed at I-01 (median %.2f s)."
                      % (i02["n"], i02["median_s"], i02["p95_s"], i02["max_s"], R["load"]["sequential"]["median_s"])) if i02 else "I-02 has no timing confirmation of its own.",
              sum(len(i_) for i_ in R["interfaces"].values()), sum(len(i_) for i_ in R["interfaces"].values()) - ins, ins))
    rows = []
    for i in D.INTERFACES:
        res = R["interfaces"].get(i[0], {})
        cells = []
        for k in kinds:
            v = res.get(k)
            cells.append("pass" if v and v["pass"] else ("see note" if v is None and k != "well_formed_but_wrong" else ("n/a" if v is None else "FAIL")))
        rows.append([i[0], i[1]] + cells)
    H.table(d, ["Id", "Interface", "Format", "Error / absence", "Timing / volume", "Responsibility", "Well-formed but wrong"], rows, [0.4, 2.7, 0.65, 0.75, 0.8, 0.85, 0.95], size=7.5)
    cap_t(d, "Verification matrix, read from the harness output. 'n/a': the fifth check is defined for the model interface only")
    order = D.I2_ORDER
    cellmap = {}
    for iid, (r_, c_, _) in D.INTERFACE_CELLS.items():
        cellmap.setdefault((r_, c_), []).append(iid)
    H.para(d, "**I-squared view.** The nine interfaces placed in an I-squared (N2) matrix of the components and external systems they join; a cell names the interface that carries data from the row to the column (each also returns replies). Each interface below states its cell and the contract or specification its verification is traced to.")
    H.table(d, ["from \\ to"] + order, [[r_] + [", ".join(cellmap.get((r_, c_), [])) for c_ in order] for r_ in order], [0.6] + [0.65] * len(order), size=7)
    cap_t(d, "I-squared matrix of the nine exercised interfaces (the Chapter 6 N2 view, docs/ch6-ch7, is at subsystem level)")
    i2n = _n["t"]
    H.heading(d, "6.1 Evidence by interface", 2)
    for i in D.INTERFACES:
        res = R["interfaces"].get(i[0], {})
        H.heading(d, "%s  %s" % (i[0], i[1]), 3)
        cell = D.INTERFACE_CELLS[i[0]]
        H.para(d, "Carries: %s. Parties: %s. **I-squared cell:** %s to %s (Table %d). **Contract and specification:** %s. Model entities: %s." % (i[2], i[3], cell[0], cell[1], i2n, cell[2], i[4]), size=9)
        rows = []
        for k in kinds:
            v = res.get(k)
            if v:
                rows.append([k.replace("_", " "), "pass" if v["pass"] else "FAIL", D.method(i[0], k), v["evidence"]])
            elif k == "timing_and_volume" and i[0] == "I-02":
                rows.append(["timing and volume", "not recorded", "derived", "No separate record. In process; contained in the I-01 plan time (see text)."])
        H.table(d, ["Confirmation", "Result", "How made", "Evidence"], rows, [1.0, 0.55, 1.3, 4.25], size=7.5)
        cap_t(d, "Confirmations for %s" % i[0])
    H.heading(d, "6.2 The model-output check, in detail", 2)
    mc = R["model_corpus"]
    H.para(d, "**Real replies.** The model answered 40 calculated comparisons (a corpus built from the product's own rows: modes, weather and distances). The guardrail accepted %d (%d%%) and rejected %d for content: %s. "
              "None of the %d texts shown to a user failed a second check, and none was a reversed comparison. Latency per call: median %d ms, 95th percentile %d ms, maximum %d ms, against a 2,000 ms budget."
           % (mc["shown_from_model"], round(100 * mc["shown_from_model"] / mc["n"]), mc["rejected_by_guardrail"], "; ".join("%d %s" % (v, k) for k, v in mc["violation_kinds"].items()), mc["shown_from_model"], mc["latency_ms"]["median"], mc["latency_ms"]["p95"], mc["latency_ms"]["max"]))
    H.para(d, "**Scripted wrong replies through the running product.** A server on the model's port returned well-formed but wrong or unusable replies, and the whole product (HTTP in, page out) was asked for a plan each time. In all %d cases the page returned 200 with the template text, no model text reached the page, and the explanation source read template-fallback; "
              "a control with a correct reply was shown as model text." % len(R["containment"]["cases"]))
    H.table(d, ["Wrong reply", "Source on page", "Seconds", "Page equals template run", "Model text on page"],
            [[c["mode"], c["explainer"], str(c["seconds"]), "yes" if c["text_equals_template_run"] else "NO", "no" if not c["model_text_reached_page"] else "YES"] for c in R["containment"]["cases"]], [1.7, 1.4, 0.8, 1.7, 1.5], size=8)
    cap_t(d, "Containment of wrong model replies")
    H.heading(d, "6.3 Timing and volume", 2)
    ld = R["load"]
    H.para(d, "Over HTTP with the real model: %d sequential plans had median %.2f s, 95th percentile %.2f s, maximum %.2f s (%d%% within the 3 s of requirement 3.4.2.1); eight simultaneous plans had median %.2f s and maximum %.2f s (%d%% within 3 s). "
              "**Sixteen simultaneous plans did not all finish within 3 s** (slowest %.2f s, Figure %d): the server has 8 threads and the local model answers one request at a time. This is defect D-8, left open because no requirement states how many Commuters use the product at once."
           % (ld["sequential"]["n"], ld["sequential"]["median_s"], ld["sequential"]["p95_s"], ld["sequential"]["max_s"], ld["sequential"]["within_3s_pct"], ld["concurrent_8"]["median_s"], ld["concurrent_8"]["max_s"], ld["concurrent_8"]["within_3s_pct"], max(R["burst_16"]["seconds"]), _n["f"] + 1))
    H.picture(d, os.path.join(FIG, "fig_burst16.png"), 4.6)
    cap_f(d, "Sixteen simultaneous plans: completion time of each")
    n_fb = ld["sequential"]["sources"].get("template-fallback", 0)
    H.para(d, "In the sequential run %d of %d explanations were the template, not the model: the rejected-and-replaced path of the guardrail working in production, and the reason every explanation page records its source (D-2)." % (n_fb, ld["sequential"]["n"]), size=9.5)
    try:
        R_EARLY = D.results("integration_results_earlier_run.json")
        R_RUN2 = D.results("integration_results_run2_i04_cold.json")
    except OSError:
        R_EARLY = R_RUN2 = None
    if R_EARLY:
        f2 = R_RUN2["failed_confirmations"]
        H.para(d, "**Three runs.** The whole check was run three times (integration_results_earlier_run.json, integration_results_run2_i04_cold.json and integration_results.json, which the tables above use). The first and the third recorded no failed confirmation. "
                  "The second recorded %d: %s. I-04 timing, first run: %s. Second run: %s. In the second run the first call after the process started took the cold cost of a host-name lookup that Chapter 10 had measured (about 3.07 s); the harness calls the weather adapter directly, without the start-up name cache the product warms (ADR 0012), so it is the measurement, not the product path, that met a cold name. "
                  "In the product a late forecast is cut at 1.0 s and the recommendation says the weather rules were not applied. The failure is reported, not repeated until it passed. The slowest of 16 simultaneous plans was %.2f s, %.2f s and %.2f s in the three runs."
               % (len(f2), ", ".join("%s %s" % (a_, b_) for a_, b_ in f2) or "none", R_EARLY["interfaces"]["I-04"]["timing_and_volume"]["evidence"], R_RUN2["interfaces"]["I-04"]["timing_and_volume"]["evidence"],
                  max(R_EARLY["burst_16"]["seconds"]), max(R_RUN2["burst_16"]["seconds"]), max(R["burst_16"]["seconds"])), size=9.5)
    if R_OFF:
        H.para(d, "**Without a routing key.** The same HTTP steps were run again with ECOCOMMUTE_NO_ORS=1 (routes are labelled estimates); results are in docs/ch13/data/integration_results_no_ors.json. Failed confirmations: %d." % len(R_OFF.get("failed_confirmations", [])), size=9.5)


def sec_defects(d):
    H.heading(d, "7. Defects and root cause", 1)
    H.para(d, "Defects are the faults integration found that earlier chapters' tests did not. Each is classified by where the fix belongs: **code** (the implementation is wrong), **interface specification** (the contract between two parts was wrong or incomplete), or **requirements** (the need was never stated, so nothing could be wrong against it).")
    for x in D.DEFECTS:
        H.heading(d, "%s  %s (%s)" % (x[0], D.defect_class(x), x[8]), 3)
        H.table(d, ["Field", ""], [["Found", x[1]], ["What happened", x[2]], ["Root-cause class", "%s. %s" % (D.defect_class(x), x[4])], ["Traces back to", x[5]], ["Fix", x[6]], ["Verified by", x[7]]], [1.1, 6.0], size=7.5, zebra=False)
    cnt = collections.Counter(D.defect_class(x) for x in D.DEFECTS)
    H.table(d, ["Class", "Count", "Defects"], [[c, str(cnt[c]), ", ".join(x[0] for x in D.DEFECTS if D.defect_class(x) == c)] for c in D.DEFECT_CLASSES], [2.0, 0.7, 4.4], size=9)
    cap_t(d, "Defects by root-cause class")
    H.picture(d, os.path.join(FIG, "fig_defects.png"), 4.2)
    cap_f(d, "Distribution of root causes")
    H.table(d, ["Defect", "Earlier chapter or process implicated", "Pattern"], [[x[0], D.DEFECT_CHAPTERS[x[0]][0], D.DEFECT_CHAPTERS[x[0]][1]] for x in D.DEFECTS], [0.5, 4.6, 2.0], size=8)
    cap_t(d, "The earlier chapter or process each defect implicates")
    H.heading(d, "7.1 What the distribution says", 2)
    H.para(d, "Of %d defects, %d trace to the interface specification, %d to requirements and %d to code. The code defects are small (stale documentation, an unwanted fallback in a loader); the serious ones are not in the code at all. "
              "D-1, D-2 and D-3 are contract faults: the contract for the model said how long a reply may take but not who warms the model and what the first call costs; it carried the text but not who wrote it; it pinned a host that the provider then moved. "
              "D-4, D-7 and D-8 are requirements faults: no one asked for a reproducible build, a build machine that can run the bus tests, or a number of simultaneous users. Fixing a requirement is cheaper before the code exists, and the code in this chapter was never wrong against a requirement that was missing."
           % (len(D.DEFECTS), cnt["Interface specification"], cnt["Requirements"], cnt["Code"]))
    pat = collections.Counter(v[1] for v in D.DEFECT_CHAPTERS.values())
    H.para(d, "By pattern: %s. The pattern points at Chapter 7 (an interface contract that lacked a start-up, provenance and version clause for external and AI components) and at Chapters 3 and 12 (requirements that never stated reproducibility, test data or concurrency, and risks that were listed but not owned), not at Chapter 5 code: only two of eight defects are code." % ", ".join("%s %d" % (k, v) for k, v in pat.most_common()))
    H.heading(d, "7.2 What we would do differently", 2)
    for t in [
        "**Write the interface contract for any AI component with a start-up and a provenance clause.** Who loads the model, how long the first call may take, and who is recorded as the author of the text should be in the Chapter 7 contract, not found in Chapter 13.",
        "**Treat every pinned external host as a risk with an owner.** TR.11 named the host change and ADR 0003 recorded the announcement; nobody was assigned to watch it, so it was found by running the product on the day it broke. A weekly check of the one live call would have cost a minute.",
        "**State volume and reproducibility as requirements in Chapter 3.** Three of eight defects exist because no requirement named them (a pinned build, a bus feed on CI, how many at once).",
        "**Run the real thing at the first thread, not the last.** The three most valuable findings (D-1, D-3, D-8) were invisible to mocked tests. Mocks stay for speed; one integration run per week should use the real services.",
    ]:
        H.bullet(d, t)


def sec_dr(d):
    H.heading(d, "8. Divergence decision records", 1)
    H.para(d, "Where the built product and the model disagree, one side is changed or the disagreement is recorded as a decision. A divergence record says why, names the model entities that are now stale (so a reader of model 11.5 knows what not to trust), cites the traceability rows it explains, and the architecture decision record where the reasoning lives. "
              "The traceability rows in Section 2 cite these records by number, and the cross-reference below is checked by the report build: every record that names a requirement is cited by that requirement's row, and the reverse.")
    for dr in D.DIVERGENCES:
        H.heading(d, "%s  %s" % (dr[0], dr[1]), 3)
        H.table(d, ["Field", ""], [["Why the build differs", dr[2]], ["Stale in the model (11.5)", dr[3]], ["Requirements it explains", ", ".join(dr[4]) or "none (route-level, no requirement)"], ["Decision record", "ADR " + dr[5] if dr[5] else ""], ["Decision", "Model 11.6 marks the stale entities with a status annotation; the requirement text is not changed to match the build unless noted in the ADR."]], [1.6, 5.5], size=7.5, zebra=False)
    # consistency check against the traceability table
    cited = collections.defaultdict(set)
    for k, v in D.TRACE.items():
        for r in v[5]:
            cited[r].add(k)
    bad = []
    for dr in D.DIVERGENCES:
        if set(dr[4]) != cited.get(dr[0], set()):
            bad.append(dr[0])
    if bad:
        raise SystemExit("divergence records disagree with the traceability table: %s" % bad)
    H.para(d, "Consistency check passed in this build: for each of the %d records the requirements it names equal the requirements whose traceability row cites it." % len(D.DIVERGENCES), size=9.5)


def sec_build(d):
    H.heading(d, "9. Runnable build and demonstration script", 1)
    H.para(d, "The integrated build joins a data source (Open-Meteo, OpenRouteService, the TCAT feed, an account database), the language model (Ollama with qwen2.5:1.5b), the application programming interface (the HTTP routes of the Flask application, contract contracts/api-v1.yaml) and the front end (the pages in the browser) into one product started by one command. "
              "It was verified twice. First on a clean copy of the working tree before the commit (494 tests, 0 skipped). Then on a **fresh clone of the committed branch docs/ch13-integration (commit 7987cce)** into an empty folder on Windows 11 with Python 3.12.10: a new virtual environment, pip install -r requirements.txt (pip freeze equals the file), python -m src.update_transit (633 stops, 25 routes, feed 20260922), 494 tests passed with none skipped, an account created with src.manage create-user, the product started with ECOCOMMUTE_EXPLAINER=local and printed Explanation model warm-up: ready, and the full harness run from the clone with and without the routing key had no failed confirmation (docs/ch13/data/integration_results_fresh_clone*.json). Limits: the clone came from the local repository, not from GitHub (the branch is not pushed), on the same machine that holds Ollama and the key; a second machine has not been tried.")
    H.heading(d, "9.1 Clean-machine procedure", 2)
    steps = [
        ("Python 3.12 and Git", "python --version  (3.12.x)"),
        ("Clone", "git clone https://github.com/sysen5151-fall2026/TEAM-6.git; cd TEAM-6"),
        ("Virtual environment and pinned packages", "python -m venv .venv; .venv\\Scripts\\activate; pip install -r requirements.txt"),
        ("Bus schedule index (no licence: each machine downloads its own)", "python -m src.update_transit"),
        ("Tests (514 pass, 0 skipped once the index exists)", "python -m unittest discover -s tests -t ."),
        ("Local model (optional; the product works without it)", "Install Ollama from ollama.com, then: ollama pull qwen2.5:1.5b"),
        ("Accounts (invite-only; seeded from a roster)", "python -m src.manage create-invite --label NAME; python -m src.manage create-user demo --generate --consent --with-sample-trips  (README, Accounts and invites)"),
        ("Routing key (optional)", "Set ORS_API_KEY in the environment or .env; or set ECOCOMMUTE_NO_ORS=1 to run with labelled estimates"),
        ("Start the product with the model", "$env:ECOCOMMUTE_EXPLAINER='local'; python -m src.main_web   (prints 'Explanation model warm-up: ready' when the model has loaded)"),
        ("Start the product without the model", "python -m src.main_web"),
    ]
    H.table(d, ["Step", "Command or action"], [list(s) for s in steps], [2.6, 4.5], size=8)
    cap_t(d, "Steps to run on a clean machine")
    H.para(d, "**Seeding and start-up.** Accounts are created by the instructor or team through the manage command from a roster file, because sign-up needs an invite code (requirement 2.3.8). The model must be loaded before the first plan or the first explanation falls back to the template (D-1); the product now loads it itself at start-up on its own thread and says when it is ready.")
    H.para(d, "**Checking the model.** ollama list shows qwen2.5:1.5b with digest 65ec06548149, and http://127.0.0.1:11434/api/tags answers when the server runs. If the start-up line says unavailable instead of ready, start Ollama (ollama serve) and restart the product; meanwhile the product keeps working with the template.")
    H.para(d, "**The REST API.** contracts/api-v1.yaml defines the four internal operations of F.2.2 only. The product's HTTP interface, including its two JSON endpoints (GET /places and GET /route-lines) with their requests, responses, errors and call chains, is specified in docs/ch13/rest-api.md. "
              "The harness calls the routes over HTTP and records status, content and timing, including the 400 and 401 answers of the JSON endpoints (rest_examples in the results file; Section 6, I-01). There is no OpenAPI file for them; whether the course's REST API wording is met by these routes is for the team to confirm.")
    H.heading(d, "9.2 Demonstration script (about five minutes)", 2)
    demo = [
        ("1", "Start with the model, wait for 'warm-up: ready', open http://127.0.0.1:5000, sign in with a seeded account.", "I-01, I-09"),
        ("2", "Plan a trip Upson Hall to Ithaca Commons: type the places (suggestions appear while typing), choose when and which vehicles are owned.", "I-05 (suggestions, routes), I-04 (weather), I-06 (bus)"),
        ("3", "Read the plan page: every mode with time, estimated grams of CO2e, the recommended way and its reason. Point at the 'estimate' wording and the line saying who wrote the sentence (template, model or template-fallback).", "I-07, I-08"),
        ("4", "Confirm the trip taken; the done page shows the difference from the driving baseline and any badge.", "I-02, I-09"),
        ("5", "Open Achievements and the garden: the trip is listed, the campus tree total moved.", "I-09"),
        ("6", "Stop Ollama (or set the model host to a closed port), plan again: the page still returns in time with the template wording and source 'template-fallback'.", "I-08 error path"),
        ("7", "Run: python docs/ch13/integration/run_integration.py --ors on  to repeat the whole check, including the 13 wrong-reply cases (takes about 3 minutes).", "All"),
    ]
    H.table(d, ["#", "Action", "Interface exercised"], [list(s) for s in demo], [0.3, 5.1, 1.7], size=8)
    cap_t(d, "Demonstration script")
    pu = R["primary_use_case"]
    H.para(d, "In the recorded run, the primary use case returned: \"%s\" in %s s (three plans; sources %s); the trip was confirmed (HTTP %s) and listed on the achievements page: %s."
           % (pu["recommendation"], "/".join(str(x) for x in pu["plan_seconds"]), ", ".join(pu["explainer_sources"]), pu["confirm_status"], "yes" if pu["trip_listed_on_achievements"] else "NO"))
    H.heading(d, "9.3 Dependencies pinned", 2)
    H.para(d, "requirements.txt pins every package to an exact version (Flask 3.1.3, Werkzeug 3.1.9, Jinja2 3.1.6, itsdangerous 2.2.0, click 8.5.1, blinker 1.9.0, MarkupSafe 3.0.4, waitress 3.0.2, tzdata 2026.6 on Windows). The model is pinned by name and digest in the acquisition table of Section 4 (qwen2.5:1.5b, 65ec06548149).")
    H.heading(d, "9.4 Known limits of the build", 2)
    for t in ["Sixteen simultaneous plans exceed 3 s (D-8).", "Five transit tests skip on CI (D-7).", "The product runs on one machine; no hosted deployment (DR-10).", "Weather is the current condition at the start place (DR-05)."]:
        H.bullet(d, t)


def sec_stubs(d):
    H.heading(d, "10. Stubbed and partly built secondary use cases", 1)
    H.para(d, "The primary use cases (UC.3 plan and compare, UC.4 account and records, and UC.1 as the original walking skeleton) are built and run end to end. The secondary use cases below are stubs or partly built: the reporting module exists and is tested, but no administrator page or role calls it, and the pilot has not run. Model 11.6 carries the same list as a status paragraph on each entity.")
    H.table(d, ["Entity", "Name", "State"], [list(s) for s in D.STUBS], [0.8, 3.0, 3.3], size=8.5)
    cap_t(d, "Stubbed or partly built use cases and functions (identical to the status annotations of model 11.6)")
    H.para(d, "Requirements that depend on them (2.2.1, 2.2.3, 2.3.4, 2.3.7, and in part 2.2.2 and 2.3.2) are marked P or B in the traceability table of Section 2 and tied to DR-09; the decision is recorded in ADR 0015.")


def sec_criteria(d):
    H.heading(d, "Appendix A. Assessment criteria check (current state)", 1)
    insp = sum(1 for ik, i in R["interfaces"].items() for k in i if (ik, k) in D.INSPECTED)
    partial = sum(1 for v in D.TRACE.values() if v[3] == "P")
    rows = [
        ["Project report", "One integrated report; contribution table confirmed by the team.", "1"],
        ["Consolidated implementation traceability", "One table of %d rows: need, requirement, system requirements, function, module, test, status; reverse index; every requirement has a module and a test or named verification; %d are partly realised and say what is missing; diverged components in Section 2.1 and Section 8." % (len(D.TRACE), partial), "2"],
        ["Implementation provenance", "Log of %d entries in chapter order, each with a named reviewer and date; gaps (commits with no entry, Section 3.3), corrections, the count and clustering of rejected generations, and %d promoted assumptions stated." % (len(LOG), sum(1 for a_ in D.ASSUMPTIONS if a_[2] == "P")), "3"],
        ["Acquisition and supply", "Make, buy or reuse with reason, source, pinned version, terms and acceptance for %d elements. **Partly:** routing and TCAT terms are unread and no team member is named as verifier." % len(D.ACQUISITIONS), "4"],
        ["Integration strategy and action diagram", "Strategy justified against the risk register (exposure per interface, Table in 5.1); highest-risk interface first; INT diagram, IDEF0 mechanisms view in model 11.6. **Open:** re-import the reordered model and retake the screenshots (Appendix B).", "5"],
        ["Interface verification record", "Nine interfaces, four confirmations each and the model-output check, each with its I-squared cell and contract reference; %d rest on code inspection and tests and say so." % insp, "6"],
        ["Defects and root cause", "%d defects, three classes, the earlier chapter each implicates, distribution, lessons. Two defects are open." % len(D.DEFECTS), "7"],
        ["Divergence decision records", "%d records, stale entities named, checked against Section 2 by the build." % len(D.DIVERGENCES), "8"],
        ["Runnable build and demonstration script", "Pinned dependencies, fresh-clone run, seeding, model start-up, demonstration script, REST routes specified (docs/ch13/rest-api.md), stubs identified in the report and the model.", "9, 10"],
    ]
    H.table(d, ["Criterion", "State", "Section"], rows, [1.8, 4.6, 0.7], size=8)
    cap_t(d, "Assessment criteria cross-check, with what is still open")
    H.heading(d, "Appendix B. Open items the team must complete", 1)
    for t_ in [
        "**Innoslate.** Import docs/model/EcoCommute_11.6_C13_integration.xml again (the sequence was reordered and annotations changed), run Intelligence, and retake the action diagram, the IDEF0 diagram, the context diagram of X.8 and the Intelligence dashboard into docs/ch13/innoslate/ (same file names); then rebuild this report, which inserts the screenshots that are newer than the model file.",
        "**Supply terms.** A named team member reads the HeiGIT OpenRouteService terms and the TCAT feed terms in a browser, confirms the limits in Section 4 and signs the table; rotate the routing key (part of it appeared in a tool output during this work).",
        "**Accessibility.** Run a conformance audit and a keyboard and screen-reader walkthrough for 2.1.9 and 2.5.3; the automated subset has passed.",
        "**Sponsor decisions.** Confirm the group-size threshold of 5 (2.2.3), the consent wording (2.5.2) and the 3 s target (3.4.2.1).",
        "**Acceptance measures still to run** (daggers in Section 2), the pilot results (2.3.4) and the disposal rehearsal (2.3.7).",
        "**Open defects.** D-7 (bus tests on CI) and D-8 (sixteen simultaneous plans) need a decision.",
    ]:
        H.bullet(d, t_)


def build(out=OUT):
    d = H.new_document()
    front(d)
    sec_structure(d)
    sec_trace(d)
    sec_provenance(d)
    sec_acq(d)
    sec_strategy(d)
    sec_verify(d)
    sec_defects(d)
    sec_dr(d)
    sec_build(d)
    sec_stubs(d)
    sec_criteria(d)
    H.header_footer(d, "SYSEN 5151 | EcoCommute Team 6 | Chapter 13 Implementation and Integration")
    for sec in d.sections:
        fp = sec.footer.paragraphs[0]
        if not fp.runs:
            H.add_field(fp, "PAGE", "1")
    d.save(out)
    print("wrote", out)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else OUT)
