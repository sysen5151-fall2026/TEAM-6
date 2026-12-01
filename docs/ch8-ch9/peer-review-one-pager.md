# EcoCommute (Team 6): one-page summary for the Milestone Check 2 review

Source: Team 6 Chapter 8-9 report (Innoslate model 11.3). Descriptions only; no ratings are suggested.

## 1. Product goal
EcoCommute is a responsive web application for students and employees. A commuter logs a trip (mode, distance, date, occupancy, feasibility settings). The app estimates the trip's CO2e from a reviewed emission factor and compares it with an always-drive baseline. It also shows weekly and monthly trends, suggests a feasible lower-carbon alternative using transparent rules (distance, weather, the commuter's settings), and explains the result. The commuter keeps the choice of travel mode. The app gives decision support, not a guarantee of safety or of actual emission reduction.

## 2. Function selected for the 2nd level
**F.2.2 Manage Reference Data**, chosen from the eight first-level functions F.2.0 to F.2.7 by a complexity count (F.2.2 scored 17, F.2.4 Manage Commute Records 16).
Reasons given in the report: it is the only first-level function that exchanges information with two external systems (Open-Meteo and the Emission Factor Publisher), it takes part in 6 of the 14 interactions of the baseline scenario, and it feeds three other functions.

## 3. Decomposition and matching asset (IDEF0 to physical module)

| 2nd-level function | Does | Performed by (mechanism) |
|---|---|---|
| F.2.2.1 Load Emission Factors | Reads a published factor file, rejects sets missing source, units, geography, methodology or version, stores accepted set as a new version | C.0.2.1 Factor Import Module |
| F.2.2.2 Select Emission Factor | Picks the factor for the trip mode and geography, returns it with provenance | C.0.2.2 Factor Lookup Module |
| F.2.2.3 Request Weather Forecast | Builds the HTTPS request from coarse area and trip time only; sends it to Open-Meteo with a timeout | C.0.2.3 Weather Client Module |
| F.2.2.4 Resolve Trip Forecast | Picks the forecast hour for the trip, keeps the timestamp, flags a missing or late response | C.0.2.4 Forecast Resolver Module |

Flows: the two threads are independent (factor thread: load, then select; forecast thread: request, then resolve). Two new internal flows connect them inside each thread: IO.23 Versioned Factor Set (F.2.2.1 to F.2.2.2) and IO.24 Forecast Query Context (F.2.2.3 to F.2.2.4). Six flows from F.2.2 are carried down: IO.6, IO.12, IO.5 in; IO.14, IO.4, IO.15 out.

## 4. How the product relates to the model (for the demo)
- The demo scenario is use case UC.1 "Review Commute Impact and Feasible Alternative": open entry form, submit a trip, factor retrieved, weather requested and returned, CO2e estimated, trend and baseline updated, alternative evaluated, result and explanation shown.
- In UC.1 the 2nd-level functions appear as: F.2.2.2 (factor retrieved for the trip), F.2.2.3 (weather requested), F.2.2.4 (forecast matched to the trip hour). F.2.2.1 (loading factors) happens before the use case, so it is not on the UC.1 screen.
- Where to look in the product: the emission figure comes from the stored factor (F.2.2.2); the weather-dependent advice uses the resolved forecast (F.2.2.3 and F.2.2.4).

## 5. Known limits (stated so reviewers do not have to guess)
- Emission factors in the running product are **placeholders** until reviewed factors are loaded; F.2.2.1 (import and validation) is specified in the model but is not part of the live demo path.
- The explanation step is a template that restates calculated values; it does not call a language model.
- The module-level split C.0.2.1 to C.0.2.4 is a physical design in the model; the current code groups this work in the Data Adapter (C.3) and the route adapter, so code directories do not map one-to-one onto the four modules yet (the report's Table 13 gives the mapping).
- The Reporting Subsystem (UC.2, institutional summary) is not implemented and is not part of the demo.
- The report states the web app implements UC.1, UC.3 (trip planner) and UC.4 (accounts); status is as reported by the team.

## 6. Where to find things
Report: `docs/ch8-ch9/EcoCommute_Team6_Ch8-Ch9_Architecture_Definition_Form.pdf` (second-level IDEF0 Figure 8, asset hierarchy Figure 12, N2 Figure 2, sequence Figure 5). Model: `docs/model/EcoCommute_11.3_C8-C9_physical_architecture.xml`.
