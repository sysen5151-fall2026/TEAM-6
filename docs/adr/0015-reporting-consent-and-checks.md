# ADR 0015: Reporting module, consent, availability tool and the automated accessibility subset

Status: **Accepted** (decision date: 2026-12-02). In the working tree of branch `docs/ch13-integration`.

## Context

The Chapter 13 traceability table (report Section 2) found seven stakeholder requirements with no implementing module and no test (2.2.1, 2.2.3, 2.2.4, 2.3.1, 2.3.3, 2.3.4, 2.5.2) and two with a module but no verification (2.1.9, 2.5.3), plus requirement 2.3.7 resting on the account export only. A requirement with neither module nor test cannot be shown to be realised.

## Decisions

1. **C.0.7 Reporting Subsystem as `src/c0_7_reporting`** (requirements 2.2.1, 2.2.2, 2.2.3, 2.3.3, 2.3.4, 2.3.7; use case UC.2). `participation_summary` returns the enrollment count, weekly active count and total CO2e for a period; every figure whose group has fewer than 5 Commuters (the proposed default, to be confirmed by the sponsor) is suppressed; the summary holds no user name, trip or place. `export_approved_aggregates` writes the approved figures at retirement. `pilot_measures` lists the measures of effectiveness and what is not yet measured. There is no administrator page or sign-in role: the module is called from code and tests, which is why UC.2 stays marked as partly built in the model (divergence record DR-09).
2. **Consent before a trip is stored** (requirement 2.5.2). A `consents` table (user, time, text version); a required box on the sign-up form; a `/consent` page; and a gate that sends an account without consent to `/consent` when it tries to confirm a trip or load sample trips. The gate is on when the server starts with `main_web` (`ECOCOMMUTE_REQUIRE_CONSENT=1`) and off in the unit tests that do not concern consent. Accounts made by the manage tool are asked on their first trip unless created with `--consent`. Rejected: a gate on every page (it would block the sign-in tests without protecting any stored trip).
3. **`src/service_check.py`** measures availability (requirement 2.2.4) by asking the log-in page for a 200 once a minute and computing the share of successful checks. The 99.5 percent target needs a pilot month; only the tool exists.
4. **Cost analysis as a test** (requirement 2.3.1): `tests/test_cost_analysis.py` reads the Chapter 11 cost model and checks the selected alternative against its share and the $750,000 baseline. This covers the one component the team costed.
5. **Automated accessibility subset** (requirements 2.1.9, 2.5.3): `tests/test_accessibility.py` checks language, title, landmark, headings, field labels, alternative text, tab order and mouse-only handlers on seven pages. It does not replace a conformance audit or an assistive-technology walkthrough; those remain open (DR-12).
6. **Open-Meteo credit on the plan page** (data licence CC BY 4.0), beside the existing OpenStreetMap credit.

## Consequences

- Requirements with no module or test: none. Requirements fully verified: 22 of 38 are built and tested; 15 are partly built or verified; 1 rests on analysis (report Section 2).
- A schema change: one added table, created if missing, no schema version change.
- The integration harness records consent for its account, because it starts the product the way a grader would.
- The sponsor must confirm the group-size threshold of 5, and the team must agree the wording of the consent text.
