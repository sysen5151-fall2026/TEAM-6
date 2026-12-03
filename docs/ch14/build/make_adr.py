"""Writes docs/adr/0016-verification-validation-and-as-built.md from the results and decisions of Chapter 14 (data14.py).

    python docs/ch14/build/make_adr.py
"""
import os

import criteria14 as C
import data14 as D

R = D.results()
OUT = os.path.join(D.ROOT, "docs", "adr", "0016-verification-validation-and-as-built.md")
met = [v["number"] for v in C.VRS if D.vr_verdict(R, v["number"])[0] == "met"]
notmet = [v["number"] for v in C.VRS if v["number"] not in met]
ks = R["activities"]["TC.10"]["stats"]
lines = [
    "# ADR 0016: Verification, validation and the as-built baseline (Chapter 14)",
    "",
    "Status: **Accepted** (decision date: 2026-12-02). Generated from `docs/ch14/build/data14.py` by `docs/ch14/build/make_adr.py`; do not edit by hand.",
    "",
    "## Context",
    "",
    "Chapter 14 verified eight verification requirements against two stakeholder needs on the operating product, validated against all %d needs, and prepared the handover. %d verification requirements were met (%s) and %d were not (%s). "
    "The decisions below are the ones the results forced; each is also a decision record in model 11.7 (DEC.2 onward)." % (len(K_ := __import__("content14").VALIDATION), len(met), ", ".join(met), len(notmet), ", ".join(notmet) or "none"),
    "",
    "## Decisions",
    "",
    "1. **The success criteria were written and hashed before any run.** `docs/ch14/build/criteria14.py` is the pre-registration; its SHA-256 is in `docs/ch14/data/criteria_freeze.json` and in the results. A threshold changed after a result is known would show as a differing hash. The file was edited once, before any run, to define the rounding tolerance of criterion 6.3.",
    "2. **A verification that finds a non-conformance corrects the product or stays open; it never rewrites the requirement.**",
]
for d_ in D.decisions(R):
    lines.append("   - **%s %s.** %s" % (d_[0], d_[1].replace("Decision: ", ""), d_[2]))
lines += [
    "3. **Methods are chosen by cost.** Each verification requirement uses the least costly method that gives credible evidence (the reason for each is in the report, Section 3): demonstration and inspection where a capability or text is to be seen, an oracle test where a right answer exists, a statistical analysis with an exact lower bound where the requirement bounds a random time, a simulation only where live sampling is dear and only if the measurements do not contradict it.",
    "4. **The simulation is set aside where the measurements contradict it.** The two-sample Kolmogorov-Smirnov test of the measured weather-call time against the Chapter 10 model gave D = %.3f (p = %.2g); the model is %s for this quantity, so verification requirement 6.7 was passed on the operating-product sample alone, as the criterion said in advance. The model is an upper bound, not a prediction, until it is recalibrated." % (ks["ks_D"], ks["ks_p"], "credible" if ks["credible"] else "not credible"),
    "5. **Model 11.7 is the as-built baseline.** Stale entities keep their text and carry the divergence of Chapter 13 and the as-built state of Chapter 14; no requirement and no need was reworded. Where product and requirement differ the difference is a record, not an edit.",
    "",
    "## Consequences",
    "",
    "- The handover states the open limit (16 simultaneous planners) and the pilot must stay below 8 or run with the model off until the sponsor sets a concurrency requirement.",
    "- %d propagation failures between needs and requirements are proposed for the next revision of the requirement set (report Section 7.3); none is applied to the model." % len(__import__("content14").PROPAGATION),
    "- Verification must be re-run after a change to C.1 to C.4 or the factor set: `python docs/ch14/verify/run_verification.py`, about 25 minutes, then rebuild the model and the report.",
    "",
]
open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
print("wrote", OUT)
