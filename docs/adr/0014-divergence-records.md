# ADR 0014: Divergence records between the model and the built product

Status: **Accepted** (decision date: 2026-12-01). Generated from `docs/ch13/build/data13.py` by `docs/ch13/build/make_adr.py`; do not edit by hand.

## Context

The product was built from the Innoslate model, and then changed by decisions the model did not follow. Chapter 13 compares the two. Where they disagree, either the model or the product changes, or the disagreement is recorded here. This ADR records 13 divergences. Each names the model entities that are stale in model 11.5, the requirements (rows of the Chapter 13 traceability table) it explains, and the ADR holding the reasoning. Model 11.6 (`docs/model/EcoCommute_11.6_C13_integration.xml`) appends a 'Divergence DR-nn' paragraph to every stale entity; the requirement text is not rewritten to match the build.

## DR-01  Plan-first web flow replaced the typed-trip entry as the primary path

- **Why the build differs.** Commuters compare every way between two places and then confirm the one they took; a typed distance form was judged slower and was removed (ADR 0002, prompt-log entry 013). The modeled UC.1 path survives only as the command-line walking skeleton.
- **Stale in the model.** UC.1.2 Present Entry Fields; UC.1.3 Enter Trip Details; UC.1.4 Submit Commute; input/outputs Entry Form, Entry Request, Commute Request; F.2.1 Collect Commute Entries; the measure of requirement 2.1.1 (a 30 s entry task)
- **Requirements it explains.** 2.1.1
- **Reasoning recorded in.** ADR 0002, 0004

## DR-02  C.4 is a guarded optional model over an authoritative template

- **Why the build differs.** A 1.5-billion-parameter model got 20 of 40 explanations wrong in Chapter 11, so it may only rephrase; the template stays the author of record and the guardrail decides what is shown (ADR 0011).
- **Stale in the model.** C.4 Explanation Model (description); UC.1.11 and UC.3.5 (performer text); requirement 2.1.10 (validation); risks TR.4, TR.17, TR.18, TR.20 (now controlled)
- **Requirements it explains.** 2.1.10
- **Reasoning recorded in.** ADR 0011

## DR-03  The local language-model server is an external system the model never showed

- **Why the build differs.** C.4 depends on a model server on the same machine (Ollama with qwen2.5:1.5b). It was missing from the context, the interface inventory and the risk cross-references. Model 11.6 adds it as X.8.
- **Stale in the model.** Context diagram and interface inventory; X.5 Hosting Provider (does not host the model); risks TR.19 and TR.21 (cross-references)
- **Requirements it explains.** 2.1.10
- **Reasoning recorded in.** ADR 0011, 0013

## DR-04  Feasibility inputs changed from not-feasible modes to owned vehicles and time limits

- **Why the build differs.** Students are assumed to own no bike or scooter; ticking a vehicle offers it, and walk and wheeled time limits replaced the typed bus time and extra-minutes boxes (ADR 0006).
- **Stale in the model.** Input/output Commuter Consent and Settings (IO.2); requirement 2.1.5 wording; the inputs of UC.1.10 Evaluate Feasible Alternatives and F.2.5
- **Requirements it explains.** 2.1.5
- **Reasoning recorded in.** ADR 0006

## DR-05  Weather is the current condition at the start place

- **Why the build differs.** The web path calls weather_adapter.current_weather; F.2.2.3 builds the query for the trip time but is not on that path.
- **Stale in the model.** Input/outputs Weather Request (IO.4) and Weather Forecast Data (IO.5); UC.1.6 and UC.1.7 (forecast for the trip time); F.2.2.3 and C.0.2.3 Weather Client Module (not on the web path); requirement 5.4.3
- **Requirements it explains.** 2.1.4
- **Reasoning recorded in.** ADR 0004, 0010

## DR-06  Emission factors are compiled in; scooter and carpool are placeholders

- **Why the build differs.** published_factors.py holds the reviewed EPA 2025 values; the web app does not read a reviewed file at run time, and the EPA table has no scooter or carpool row.
- **Stale in the model.** F.2.2.1 Load Emission Factors and C.0.2.1 Factor Import Module (not on the web path); input/output Reviewed Emission Factors (IO.6); X.4 Emission Factor Publisher and F.5 Publish Emission Factors (no ingestion happens); requirement 2.4.1
- **Requirements it explains.** 2.1.16, 2.4.1
- **Reasoning recorded in.** ADR 0010

## DR-07  The plan path calls the services concurrently with a name cache

- **Why the build differs.** Chapter 11 selected alternative D from five; the build changed from sequential dispatch (ADR 0012).
- **Stale in the model.** Scenario SIM.1 and its actions t.1.1 to t.1.18 (describe the as-built sequential path); alternative AL.A (as built, now superseded by AL.D); decision DEC.1 (status: built)
- **Requirements it explains.** 2.1.2
- **Reasoning recorded in.** ADR 0012

## DR-08  The routing provider moved hosts and the geocoder changed path

- **Why the build differs.** api.openrouteservice.org was retired on 2026-11-24 (HTTP 410). Directions and place search were moved to api.heigit.org (integration defect D-3).
- **Stale in the model.** X.6 Route Service (host and interface description); input/outputs Route Request and Route Options; requirement 5.5.3 evidence; risk TR.11 (the host change happened)
- **Requirements it explains.** 2.1.11, 2.1.18
- **Reasoning recorded in.** ADR 0003, 0013

## DR-09  Institutional reporting is built as a module without an administrator interface; pilot results are not available

- **Why the build differs.** The pilot has not run and no administrator page or role exists. src/c0_7_reporting computes the participation summary with small-group suppression, the retirement export and the list of pilot measures; it is called from code and tests only. UC.2 is therefore a partly built secondary use case.
- **Stale in the model.** UC.2 Provide Approved Aggregate Summary; F.2.7 Summarize Pilot Results; C.0.7 Reporting Subsystem; X.2 Pilot Administrator (no interface); OP.3 Evaluate Pilot Performance; requirements 2.2.1, 2.2.3, 2.3.4, 2.3.7 (and 2.3.2 and 2.2.2 in part)
- **Requirements it explains.** 2.2.1, 2.2.2, 2.2.3, 2.3.2, 2.3.4, 2.3.7
- **Reasoning recorded in.** ADR 0014, 0015

## DR-10  Operations and coarse location are not built as modeled; consent now is

- **Why the build differs.** The product runs on a team computer, not a hosted service; stored trips keep place labels finer than a coarse area (TR.10). Consent is recorded and enforced before a trip is stored (ADR 0015); the availability tool exists but no pilot month has been measured.
- **Stale in the model.** X.5 Hosting Provider and F.6 Provide Hosting Service (not used); F.2.0 Operate Service; OP.1 Protect Personal Data and Consent (built for consent only); OP.2 Operate Service; OP.4 Retire Service; requirements 2.2.4, 2.3.3, 2.3.6, 2.5.1, 2.5.2
- **Requirements it explains.** 2.2.4, 2.3.3, 2.3.6, 2.5.1, 2.5.2
- **Reasoning recorded in.** ADR 0009, 0014, 0015

## DR-11  Weekly and monthly totals are not windowed

- **Why the build differs.** update_trends sums every stored trip (prompt-log entry 009).
- **Stale in the model.** UC.1.9 Update Trends and Compare Baseline (windows); F.2.4 Manage Commute Records (weekly and monthly outputs); requirement 2.1.6
- **Requirements it explains.** 2.1.6
- **Reasoning recorded in.** ADR 0014

## DR-12  Accessibility is checked by an automated subset only

- **Why the build differs.** The pages carry a language, a title, one main landmark, labelled fields and alternative text, and a test checks that on seven pages. No conformance audit or assistive-technology walkthrough was made, so the requirements are partly verified.
- **Stale in the model.** Requirements 2.1.9 and 2.5.3 (status: partly verified); need 1.5.3 Verify accessibility before the pilot
- **Requirements it explains.** 2.1.9, 2.5.3
- **Reasoning recorded in.** ADR 0014

## DR-13  Two web routes trace to no use case

- **Why the build differs.** /demo loads labelled sample trips and /reset clears an account's trips; neither is a modeled step (docs/route-table.md).
- **Stale in the model.** UC.3 (no step for loading sample data or clearing trips); UC.4.5 (log-out and data export only loosely covered)
- **Requirements it explains.** none (route-level)
- **Reasoning recorded in.** ADR 0014

## Stubbed secondary use cases

- UC.2 Provide Approved Aggregate Summary: partly built: summary and small-group suppression in src/c0_7_reporting; no administrator page or role
- F.2.7 Summarize Pilot Results: partly built: summary, measures list and retirement export in code; no administrator interface
- C.0.7 Reporting Subsystem: partly built as src/c0_7_reporting (called from code and tests only)
- OP.3 Evaluate Pilot Performance: stub: the measures list exists, the pilot has not run
- OP.4 Retire Service: partly built: export of approved aggregates; the disposal and deletion rehearsal has not been run
- UC.1 Review Commute Impact and Feasible Alternative: command-line walking skeleton only, with stub participants X.1 simulation and X.3 stub
