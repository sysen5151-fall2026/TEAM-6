# ADR 0016: Verification, validation and the as-built baseline (Chapter 14)

Status: **Accepted** (decision date: 2026-12-02). Generated from `docs/ch14/build/data14.py` by `docs/ch14/build/make_adr.py`; do not edit by hand.

## Context

Chapter 14 verified eight verification requirements against two stakeholder needs on the operating product, validated against all 29 needs, and prepared the handover. 7 verification requirements were met (6.1, 6.2, 6.3, 6.4, 6.6, 6.7, 6.8) and 1 were not (6.5). The decisions below are the ones the results forced; each is also a decision record in model 11.7 (DEC.2 onward).

## Decisions

1. **The success criteria were written and hashed before any run.** `docs/ch14/build/criteria14.py` is the pre-registration; its SHA-256 is in `docs/ch14/data/criteria_freeze.json` and in the results. A threshold changed after a result is known would show as a differing hash. The file was edited once, before any run, to define the rounding tolerance of criterion 6.3.
2. **A verification that finds a non-conformance corrects the product or stays open; it never rewrites the requirement.**
   - **DEC.2 correct the product, not requirement 2.1.3 (non-conformance NC-1).** Chapter 14 verification 6.2 found that the plan page showed the factor source but not the factor version or the distance convention that requirement 2.1.3 asks for (First run of TC.4 (2026-12-02): 0 of 50 pages carried source, version and convention; missing: version on 50, convention on 50.). Decision: the requirement stays as written and the product was changed (plan page, src/c1_web_front_end), then TC.4 was run again (ADR 0016). A requirement is never reworded to match what was built.
   - **DEC.3 3.4.2.1 kept open and the requirement unchanged (non-conformance NC-2).** 16 users at once: 66 of 80 within 3 s, lower bound 0.740 against 0.90; the slowest three took 3.60, 3.70, 3.77 s. Decision: requirement 3.4.2.1 is not reworded and no waiver is claimed by the team; the condition is recorded as an open non-conformance with the mitigation in the report (Section 5.5) and carried into the handover as a known limit (ADR 0016).
   - **DEC.4 model 11.7 is the as-built baseline.** Model 11.7 is the as-built model of EcoCommute at the end of Chapter 14. Stale entities keep their original text and carry two closing paragraphs: the divergence of Chapter 13 and the as-built state of Chapter 14. No requirement and no stakeholder need is reworded; where the product and a requirement still differ the difference is a recorded divergence or non-conformance, not an edit (ADR 0016).
3. **Methods are chosen by cost.** Each verification requirement uses the least costly method that gives credible evidence (the reason for each is in the report, Section 3): demonstration and inspection where a capability or text is to be seen, an oracle test where a right answer exists, a statistical analysis with an exact lower bound where the requirement bounds a random time, a simulation only where live sampling is dear and only if the measurements do not contradict it.
4. **The simulation is set aside where the measurements contradict it.** The two-sample Kolmogorov-Smirnov test of the measured weather-call time against the Chapter 10 model gave D = 0.995 (p = 2.3e-92); the model is not credible for this quantity, so verification requirement 6.7 was passed on the operating-product sample alone, as the criterion said in advance. The model is an upper bound, not a prediction, until it is recalibrated.
5. **Model 11.7 is the as-built baseline.** Stale entities keep their text and carry the divergence of Chapter 13 and the as-built state of Chapter 14; no requirement and no need was reworded. Where product and requirement differ the difference is a record, not an edit.

## Consequences

- The handover states the open limit (16 simultaneous planners) and the pilot must stay below 8 or run with the model off until the sponsor sets a concurrency requirement.
- 7 propagation failures between needs and requirements are proposed for the next revision of the requirement set (report Section 7.3); none is applied to the model.
- Verification must be re-run after a change to C.1 to C.4 or the factor set: `python docs/ch14/verify/run_verification.py`, about 25 minutes, then rebuild the model and the report.
