# Innoslate screenshots for Chapter 14

The assistant drove the team's Innoslate project through Chrome (2026-12-02) and found these views work. The report inserts each PNG below that is **newer than the model file**, so retake or touch them after every re-import.

| File | How it was made in Innoslate |
|---|---|
| `intelligence_11_7.png` | Intelligence > Run; the whole dashboard (done by the team: 71 percent, warnings only) |
| `verification_requirements_labels.png` | Database > class Requirement > search `verify`: the Labels column shows Test, Analysis, Demonstration, Inspection, Modeling & Simulation on 6.1 to 6.8 |
| `test_case_status.png` | Database > class Test Case > click TC.7 > Attributes tab: Set Up, Expected Result, Actual Result, Status = Failed |
| `vcrm_innoslate.png` | Database > class Test Case > Matrix > Top (X Axis) = Query `class:"Requirement" verify`, Relationship Type = `verifies` |
| `trace_diagram_innoslate.png` | Optional, not made: Innoslate's generated Requirement Diagram of 2.1.2 holds about 40 boxes with long text and is unreadable on a page; the report uses Figure 1, drawn from the model's traced-to relationships |

Checks done in Innoslate on the first import: the 8 verification requirements carry their method label; all 11 Test Cases exist with Status and Actual Result; the `verifies` matrix is the one in the report; TC.7 shows Failed.

Found on the first import: the link from each Test Case to Test Suite TS.1 was dropped (Innoslate does not accept a Test Case "related to" an Artifact). The builder now uses "sourced by" (the Artifact link an Action has); re-import the regenerated XML into a new project and check that TS.1 lists the Test Cases under Relationships > Active (source of).

Second import (project EcoCommute_11.7_new, 2026-12-02): TS.1 lists all 11 Test Cases under Relationships > Active > source of (`as_built_test_suite.png`); the other screenshots were retaken or kept from the first import (identical content); Intelligence 71 percent, warnings only.

VCRM as an Innoslate spreadsheet (Lab Manual 14.2.1): Database > class Test Case > Matrix > X axis Query `class:"Requirement" verify`, relationship `verifies` > **Export to Artifact > Export to an Existing Artifact** > VCRM.1 (the same matrix is also in Reports > Matrix Report (XLSX)). Test Plan TP.1 (label Test Plan Document) is in the model from the third import.
